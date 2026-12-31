"""Generate a separate, release-bound SQ fiscal runner."""
import hashlib
from pathlib import Path
import sys

PIN = "a72e27988007706b2feb6f65fd6179142db29b418bb4b416fbdfd59146e8c645"


def build(raw):
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Unexpected fixed fiscal runner")
    source = raw.decode()
    start = source.index("    prior_receipt = json.loads")
    end = source.index("    spec = importlib", start)
    # This is a separate input provider. The pinned development runner keeps its
    # full custody replay, including verification of assets not used in calculation.
    source = source[:start] + source[end:]
    old = '    src = Inputs(root)\n'
    assert source.count(old) == 1
    source = source.replace(old, '    src = PublicCalculationInputs(root)\n')
    boundary = source.index('\ndef write_csv')
    source = source[:boundary] + '''

class PublicCalculationInputs(Inputs):
    def __init__(self, root):
        super().__init__(root)
        from js import spePublicManifestDigest
        contract = Path("/spe/public-assets.json").read_bytes()
        if hashlib.sha256(contract).hexdigest() != str(spePublicManifestDigest):
            raise ValueError("Fiscal public contract digest differs")
        release = json.loads(contract)
        if release["engine"] != "d8ccf8cd3cff2e7d2cd74a2b1fa9724e8518ec74":
            raise ValueError("Fiscal public contract engine differs")
        self.assets = release["files"]

    def raw(self, commit, path):
        expected = self.assets.get(f"git-blobs/{commit}/{path}")
        if expected is None:
            raise ValueError("Undeclared fiscal calculation input: " + path)
        data = super().raw(commit, path)
        observed = self.receipts[commit, path]
        actual = {key: observed[key] for key in ("bytes", "sha256")}
        self.verify("public_calculation_input_bytes", actual == expected)
        return data

''' + source[boundary:]
    compile(source, "<public-sq-fiscal>", "exec")
    return source


if __name__ == "__main__":
    print(build(Path(sys.argv[1]).read_bytes()), end="")
