"""Estado da coleta no Cloud Storage (para rodar em container efêmero).

O pipeline compara cada coleta com o histórico anterior (`*_historico.csv`)
para saber o que é novo, o que mudou e o que saiu do ar — é isso que alimenta
o termômetro de bairros. Num Cloud Run Job o disco some ao fim da execução,
então o histórico vive em `RADAR_ESTADO_GCS` (ex.: gs://bucket/estado):

- `baixar()` no início traz os históricos para `config.OUTPUT_DIR`;
- `enviar()` depois de cada alvo devolve os históricos atualizados.

Sem `RADAR_ESTADO_GCS` (execução local) as duas funções não fazem nada.
"""
import os
from pathlib import Path

from . import config


def _destino() -> tuple[str, str] | None:
    uri = os.getenv("RADAR_ESTADO_GCS", "").strip()
    if not uri:
        return None
    if not uri.startswith("gs://"):
        raise ValueError(f"RADAR_ESTADO_GCS deve começar com gs://, recebido: {uri}")
    bucket, _, prefixo = uri[len("gs://"):].partition("/")
    return bucket, prefixo.strip("/")


def _bucket(nome: str):
    from google.cloud import storage

    return storage.Client(project=config.PROJECT_ID).bucket(nome)


def baixar() -> int:
    destino = _destino()
    if not destino:
        return 0
    bucket_nome, prefixo = destino
    saida = Path(config.OUTPUT_DIR)
    saida.mkdir(parents=True, exist_ok=True)
    n = 0
    for blob in _bucket(bucket_nome).list_blobs(prefix=f"{prefixo}/"):
        nome = blob.name.rsplit("/", 1)[-1]
        if nome.endswith("_historico.csv"):
            blob.download_to_filename(str(saida / nome))
            n += 1
    print(f"Estado: {n} históricos baixados de gs://{bucket_nome}/{prefixo}/")
    return n


def enviar() -> int:
    destino = _destino()
    if not destino:
        return 0
    bucket_nome, prefixo = destino
    bucket = _bucket(bucket_nome)
    n = 0
    for arquivo in sorted(Path(config.OUTPUT_DIR).glob("*_historico.csv")):
        bucket.blob(f"{prefixo}/{arquivo.name}").upload_from_filename(str(arquivo))
        n += 1
    print(f"Estado: {n} históricos enviados para gs://{bucket_nome}/{prefixo}/")
    return n
