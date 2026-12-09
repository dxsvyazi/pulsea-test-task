import uvicorn

from pulsea.project.configs.service import ServiceSettings


def main() -> None:
  settings = ServiceSettings()

  uvicorn.run(
    "pulsea.bootstrap:create_app",
    host=settings.host,
    port=settings.port,
    reload=settings.reload,
    workers=settings.workers,
    factory=True,
    access_log=False,
  )


if __name__ == "__main__":
  main()
