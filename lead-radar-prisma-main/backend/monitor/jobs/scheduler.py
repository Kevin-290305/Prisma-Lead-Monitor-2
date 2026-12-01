from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from monitor.config import settings
from monitor.services.polling import executar_polling
from monitor.services.scan import executar_varredura
from monitor.utils.logjson import log

scheduler = AsyncIOScheduler(timezone=settings.timezone)


async def _job_varredura() -> None:
    await executar_varredura(gatilho="cron")


def _agendar() -> None:
    for job_id in ("varredura", "polling"):
        if scheduler.get_job(job_id):
            scheduler.remove_job(job_id)
    if settings.cron_enabled:
        scheduler.add_job(_job_varredura, CronTrigger.from_crontab(settings.cron_expression, timezone=settings.timezone),
                          id="varredura", max_instances=1, coalesce=True, misfire_grace_time=300)
    if settings.polling_enabled:
        scheduler.add_job(executar_polling, "interval", minutes=max(1, settings.polling_intervalo_min),
                          id="polling", max_instances=1, coalesce=True)


def iniciar() -> None:
    _agendar()
    scheduler.start()
    log("info", "agendador_iniciado", cron=settings.cron_enabled, expressao=settings.cron_expression,
        polling=settings.polling_enabled, fuso=settings.timezone)


def reagendar() -> None:
    if scheduler.running:
        _agendar()
        log("info", "agendador_reconfigurado", cron=settings.cron_enabled, expressao=settings.cron_expression,
            polling=settings.polling_enabled)


def parar() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)


def proxima_varredura() -> str | None:
    job = scheduler.get_job("varredura") if scheduler.running else None
    return job.next_run_time.isoformat() if job and job.next_run_time else None
