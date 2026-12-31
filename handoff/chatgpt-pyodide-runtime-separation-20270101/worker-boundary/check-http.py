"""Exercise Worker retrieval and hand the resulting bytes to fixed Python readers."""
import base64
import csv
import json
import os
from pathlib import Path
import sys
import tempfile

from playwright.sync_api import sync_playwright

root = Path(sys.argv[2]).resolve()
sys.path.insert(0,str(root))
import CommonBase
import ExportDemand

env = {"SPE_NATIVE_TAX_POLICY":"SQ", "SPE_AC_GROWTH":"0", "SPE_RISK_CASE":"COMPOUND",
       "SPE_SS_PREMIUM_REVISION":"R100"}
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=sys.argv[1],args=["--no-sandbox"])
    page = browser.new_page()
    page.goto("http://127.0.0.1:8792/")
    result = page.evaluate("""env => new Promise(resolve => {
      const worker = new Worker('/worker-boundary/SQInputs.worker.mjs',{type:'module'});
      worker.onmessage = ({data}) => {
        worker.terminate();
        if (data.files) data.files = Object.fromEntries(Object.entries(data.files).map(
          ([k,v]) => [k,btoa(String.fromCharCode(...v))]));
        resolve(data);
      };
      worker.onerror = error => resolve({type:'error',message:error.message});
      worker.postMessage({env});
    })""",env)
    browser.close()
assert result["type"]=="official-inputs", result
with tempfile.TemporaryDirectory() as temp:
    for name in ("SPE_COMMON_BASE_CSV","SPE_EXPORT_PATH_CSV"):
        requested = result["env"][name]
        path = Path(temp)/Path(requested).name
        path.write_bytes(base64.b64decode(result["files"][requested]))
        os.environ[name] = str(path)
    with open(os.environ["SPE_COMMON_BASE_CSV"],newline="") as stream:
        assert CommonBase.validate(list(csv.DictReader(stream)),True)
    assert sorted(ExportDemand._path()) == list(range(2027,2076))
print("PASS: Chromium module Worker and official Python input readers")
