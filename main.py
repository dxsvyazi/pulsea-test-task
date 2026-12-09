import uvicorn
from pulsea.project.configs.service import ServiceSettings


def main() -> None:
  settings = ServiceSettings()

  uvicorn.run(
    "pulsea.bootstrap:create_app",
    host=settings.SERVICE_HOST,
    port=settings.SERVICE_PORT,
    reload=settings.SERVICE_RELOAD,
    workers=settings.SERVICE_WORKERS,
    factory=True,
    access_log=False,
  )


if __name__ == "__main__":
  main()
