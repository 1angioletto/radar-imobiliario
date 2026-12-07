"""Publicação opcional dos anúncios coletados no Pub/Sub."""
import json

from .. import config

_publisher = None
_topic_path = None


def _get_publisher():
    global _publisher, _topic_path
    if _publisher is None:
        from google.cloud import pubsub_v1

        _publisher = pubsub_v1.PublisherClient()
        _topic_path = _publisher.topic_path(config.PROJECT_ID, config.PUBSUB_TOPIC_ID)
    return _publisher, _topic_path


def publicar_seguro(imovel: dict) -> None:
    """Publica sem nunca derrubar a coleta em caso de erro."""
    if not config.ENABLE_PUBSUB:
        return
    try:
        publisher, topic_path = _get_publisher()
        payload = json.dumps(imovel, ensure_ascii=False, default=str).encode("utf-8")
        future = publisher.publish(
            topic_path,
            payload,
            cidade=str(imovel.get("cidade", "")),
            estado=str(imovel.get("estado", "")),
            tipo=str(imovel.get("tipo_imovel", "")),
            fonte=str(imovel.get("fonte", "")),
        )
        future.result(timeout=15)
    except Exception as e:  # noqa: BLE001
        print(f"Erro ao publicar no Pub/Sub (ignorado): {e}")


def publicar_lote(imoveis: list[dict]) -> None:
    """Publica vários anúncios e espera todos no final (bem mais rápido)."""
    if not config.ENABLE_PUBSUB or not imoveis:
        return
    try:
        publisher, topic_path = _get_publisher()
        futures = [
            publisher.publish(
                topic_path,
                json.dumps(i, ensure_ascii=False, default=str).encode("utf-8"),
                cidade=str(i.get("cidade", "")),
                estado=str(i.get("estado", "")),
                tipo=str(i.get("tipo_imovel", "")),
                fonte=str(i.get("fonte", "")),
            )
            for i in imoveis
        ]
        falhas = 0
        for f in futures:
            try:
                f.result(timeout=30)
            except Exception:  # noqa: BLE001
                falhas += 1
        if falhas:
            print(f"Pub/Sub: {falhas}/{len(futures)} mensagens falharam (ignorado).")
    except Exception as e:  # noqa: BLE001
        print(f"Erro ao publicar no Pub/Sub (ignorado): {e}")
