from typing import Optional

from monitor.utils.text import sem_acento


def is_primeira_etapa(
    stage_id: Optional[str],
    stage_name: Optional[str],
    stage_info: Optional[dict],
    ids: list[str],
    nomes: list[str],
    usar_indice_zero: bool,
    pipeline_ids: list[str],
) -> bool:
    """stage_info: {'index': int, 'pipelineId': str} obtido da API do DataCrazy (ou None)."""
    if stage_id and str(stage_id) in {str(i) for i in ids}:
        return True
    if stage_name and sem_acento(stage_name) in {sem_acento(n) for n in nomes}:
        return True
    if usar_indice_zero and stage_info is not None:
        try:
            idx = int(stage_info.get("index"))
        except (TypeError, ValueError):
            return False
        if idx == 0:
            pid = stage_info.get("pipelineId")
            return not pipeline_ids or (pid is not None and str(pid) in {str(p) for p in pipeline_ids})
    return False
