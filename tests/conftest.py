import pytest

from agente import config


@pytest.fixture(autouse=True)
def datos_temporales(tmp_path, monkeypatch):
    """Redirige data/ a una carpeta temporal: los tests nunca tocan tus datos reales."""
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    return tmp_path
