#!/usr/bin/env python3
"""Independent safety probes; reads public code only and changes no inputs."""
import importlib.util, json, pathlib, hashlib
ROOT=pathlib.Path(__file__).resolve().parents[2]
path=ROOT/"bin/correct-refs.py"
spec=importlib.util.spec_from_file_location("independent_public_refs",path)
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
text="### 基本信息\n| P主 | creator:ilem |\n### 创作团队\n- **P主/作者**: AnotherProducer - retained conflicting credit\n"
new,changes=mod.fill_creator_name(text,{"ilem":"ilem"})
raw="待核:yan-he"
normalized,token_changes=mod._normalize_singer_tokens(raw)
checks=[{"id":"P2-PUBLIC-001","name":"preserve_different_latin_creator_credit","input":text,"expected":text,"observed":new,"changes":changes,"passed":new==text},
{"id":"P2-PUBLIC-002","name":"preserve_uncertainty_prefixed_singer","input":raw,"expected":raw,"observed":normalized,"changes":token_changes,"passed":normalized==raw}]
print(json.dumps({"code_path":"bin/correct-refs.py","code_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"checks":checks},ensure_ascii=False,indent=2))
raise SystemExit(0 if all(x["passed"] for x in checks) else 1)
