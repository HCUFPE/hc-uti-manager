import os
import sys

SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from providers.implementations.aghu_cirurgia_provider import get_sql_query


def test_obter_cirurgia_aghu_uses_scheduled_map_date_and_prev_time():
    sql = get_sql_query("obter_cirurgia_aghu.sql")

    # Data da cirurgia deve vir da data oficial do mapa (cir.data)
    assert "TO_CHAR(cir.data, 'DD-MM-YYYY') AS \"Data da Cirurgia\"" in sql

    # Hora de início deve priorizar dthr_prev_inicio com fallback para dthr_inicio_cirg
    assert (
        "TO_CHAR(COALESCE(cir.dthr_prev_inicio, cir.dthr_inicio_cirg), 'HH24:MI') AS \"Hora de Início\""
        in sql
    )

    # Não deve usar dthr_inicio_cirg como fonte da Data da Cirurgia nem no ORDER BY
    assert "TO_CHAR(cir.dthr_inicio_cirg, 'DD-MM-YYYY')" not in sql
    assert "CASE WHEN DATE(cir.data) >= CURRENT_DATE THEN 0 ELSE 1 END" in sql
    assert "COALESCE(cir.dthr_prev_inicio, cir.data) ASC" in sql

    # Mantém filtros críticos intactos
    assert "cir.situacao <> 'CANC'" in sql
    assert "cir.unf_seq = ANY(:unf_seqs)" in sql
