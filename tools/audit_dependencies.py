"""Check installed package versions against Google's OSV database."""

import json
from importlib.metadata import distributions
from urllib.request import Request, urlopen


def main():
    packages = sorted({(d.metadata["Name"], d.version.split("+")[0]) for d in distributions() if d.metadata["Name"]})
    queries = [{"package": {"name": name, "ecosystem": "PyPI"}, "version": version} for name, version in packages]
    request = Request("https://api.osv.dev/v1/querybatch", data=json.dumps({"queries": queries}).encode(), headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=45) as response:
        results = json.load(response)["results"]
    if len(results) != len(packages):
        raise RuntimeError("OSV returned an incomplete result.")

    if any(row.get("next_page_token") for row in results):
        raise RuntimeError("OSV paginated its response; audit was incomplete.")

    affected = 0
    for (name, version), row in zip(packages, results):
        ids = [item["id"] for item in row.get("vulns", [])]
        if ids:
            affected += 1
            print(f"{name}=={version}: {', '.join(ids)}")
    print(f"Scanned {len(packages)} versioned packages; {affected} with matching OSV advisories.")
    return bool(affected)


if __name__ == "__main__":
    raise SystemExit(main())
