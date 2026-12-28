import httpx

from app.core.config import settings
from app.services.piston_client import RUNTIMES


def main():
    with httpx.Client(base_url=settings.piston_url.rstrip("/") + "/", timeout=300) as client:
        response = client.get("runtimes")
        response.raise_for_status()
        installed = {(entry["language"], entry["version"]) for entry in response.json()}

        for package, language, version, _ in RUNTIMES.values():
            if (language, version) in installed:
                continue
            print(f"Installing {package} {version}", flush=True)
            response = client.post("packages", json={"language": package, "version": version})
            if not response.is_success:
                raise RuntimeError(f"Could not install {package} {version}: {response.text}")

        response = client.get("runtimes")
        response.raise_for_status()
        installed = {(entry["language"], entry["version"]) for entry in response.json()}
        for _, language, version, _ in RUNTIMES.values():
            if (language, version) not in installed:
                raise RuntimeError(f"Piston runtime not available: {language} {version}")
        print("Piston runtimes ready", flush=True)


if __name__ == "__main__":
    main()
