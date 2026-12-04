"""Adds Google's Gemma 4 E2B vision and audio encoders to a text-only NPU .litertlm.

The SM8450 NPU builds of Gemma 4 E2B ship only the text model. This script
downloads just the six vision/audio sections (about 332 MB) of Google's
gemma-4-E2B-it.litertlm with an HTTP range request, and packs them next to the
untouched sections of the input file. The text model keeps running on the NPU;
the vision encoder runs on the GPU and the audio encoder on the CPU.

Every section of the output is a byte-for-byte copy of its source, which the
script checks with SHA-256 before it finishes.

  pip install litert-lm-builder
  python add_multimodal_encoders.py gemma4-e2b-qat_sm8450.litertlm \
      gemma4-e2b-qat-multimodal_sm8450.litertlm
"""

import argparse
import hashlib
import pathlib
import struct
import subprocess
import sys
import tempfile
import urllib.request

from litert_lm_builder import litertlm_header_schema_py_generated as schema
from litert_lm_builder import litertlm_peek

OFFICIAL_URL = (
    "https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm/"
    "resolve/main/gemma-4-E2B-it.litertlm"
)
# Section model_type -> TOML extras, as in Google's file.
ENCODERS = {
    "audio_encoder_hw": 'backend_constraint = "cpu"\n',
    "audio_adapter": 'backend_constraint = "cpu"\n',
    "end_of_audio": "",
    "vision_encoder": 'prefer_activation_type = "fp16"\n',
    "vision_adapter": 'backend_constraint = "cpu"\n',
    "end_of_vision": "",
}


def read_sections(header: bytes):
  end = struct.unpack("<Q", header[24:32])[0]
  objs = schema.LiteRTLMMetaData.GetRootAs(header[32:end], 0).SectionMetadata()
  out = []
  for i in range(objs.ObjectsLength()):
    o = objs.Objects(i)
    out.append((litertlm_peek.get_model_type(o), o.DataType(),
                o.BeginOffset(), o.EndOffset()))
  return out


def http_range(start: int, end: int) -> bytes:
  req = urllib.request.Request(OFFICIAL_URL,
                               headers={"Range": f"bytes={start}-{end - 1}"})
  with urllib.request.urlopen(req, timeout=120) as r:
    data = r.read()
  if len(data) != end - start:
    raise IOError(f"short read: {len(data)} of {end - start} bytes")
  return data


def sha256_of(path: pathlib.Path, begin: int, end: int) -> str:
  h = hashlib.sha256()
  with open(path, "rb") as f:
    f.seek(begin)
    left = end - begin
    while left:
      b = f.read(min(left, 1 << 24))
      h.update(b)
      left -= len(b)
  return h.hexdigest()


def main():
  ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
  ap.add_argument("input", type=pathlib.Path, help="text-only NPU .litertlm")
  ap.add_argument("output", type=pathlib.Path, help="new .litertlm to write")
  args = ap.parse_args()
  if args.output.exists():
    sys.exit(f"{args.output} already exists")

  with open(args.input, "rb") as f:
    in_header = f.read(1 << 18)
  in_secs = read_sections(in_header)
  if any(t and t.removeprefix("tf_lite_") in ENCODERS for t, *_ in in_secs):
    sys.exit("input already has vision/audio sections")

  official = [s for s in read_sections(http_range(0, 1 << 18))
              if s[0] and s[0].removeprefix("tf_lite_") in ENCODERS]
  lo, hi = min(s[2] for s in official), max(s[3] for s in official)
  print(f"Downloading {len(official)} sections, {(hi - lo) / 1e6:.0f} MB ...")
  blob = http_range(lo, hi)

  with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
    tmp = pathlib.Path(tmp)
    unpacked = tmp / "unpacked"
    litertlm_peek.peek_litertlm_file(str(args.input), str(unpacked),
                                     open(tmp / "peek.txt", "w"))
    # Keep LlmMetadata as the original binary: a text round trip drops fields
    # the builder's proto does not know.
    for model_type, dtype, b, e in in_secs:
      if dtype == schema.AnySectionDataType.LlmMetadataProto:
        with open(args.input, "rb") as f:
          f.seek(b)
          (unpacked / "LlmMetadata.pb").write_bytes(f.read(e - b))
    toml = (unpacked / "model.toml").read_text(encoding="utf-8")
    toml = toml.replace('data_path = "LlmMetadataProto.pbtext"',
                        'data_path = "LlmMetadata.pb"')

    expected = {}
    for model_type, _, b, e in official:
      name = model_type.removeprefix("tf_lite_")
      part = blob[b - lo:e - lo]
      (unpacked / f"{name}.tflite").write_bytes(part)
      expected[model_type] = hashlib.sha256(part).hexdigest()
      toml += (f'\n[[section]]\nmodel_type = "{name}"\n'
               f'section_type = "TFLiteModel"\n{ENCODERS[name]}'
               f'data_path = "{name}.tflite"\n')
    (unpacked / "multimodal.toml").write_text(toml, encoding="utf-8")

    builder = pathlib.Path(sys.executable).with_name("litert-lm-builder")
    subprocess.run([str(builder), "toml", "--path",
                    str(unpacked / "multimodal.toml"), "output", "--path",
                    str(args.output), "--weights-in-model-graph",
                    "--dedupe-shared-weights=false"], check=True)

  # Verify: input sections unchanged, encoder sections identical to Google's.
  for model_type, _, b, e in in_secs:
    expected.setdefault(model_type or f"type{_}", sha256_of(args.input, b, e))
  with open(args.output, "rb") as f:
    out_secs = read_sections(f.read(1 << 18))
  for model_type, dtype, b, e in out_secs:
    key = model_type or f"type{dtype}"
    if sha256_of(args.output, b, e) != expected.get(key):
      args.output.unlink()
      sys.exit(f"section {key} does not match its source")
  print(f"OK: {args.output} ({args.output.stat().st_size / 1e9:.2f} GB), "
        f"{len(out_secs)} sections verified")


if __name__ == "__main__":
  main()
