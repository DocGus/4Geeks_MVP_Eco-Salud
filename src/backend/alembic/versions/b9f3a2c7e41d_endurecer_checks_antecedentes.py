"""endurecer checks de antecedentes

Revision ID: b9f3a2c7e41d
Revises: 538f95361a8f
Create Date: 2026-12-02

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b9f3a2c7e41d"
down_revision: str | Sequence[str] | None = "538f95361a8f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Reemplaza tres CHECK por sus reglas validadas."""
    op.drop_constraint(
        "ck_actividades_fisicas_horas_por_semana",
        "actividades_fisicas",
        type_="check",
    )
    op.create_check_constraint(
        "ck_actividades_fisicas_horas_por_semana",
        "actividades_fisicas",
        "horas_por_semana >= 0 "
        "AND MOD(horas_por_semana * 2, 1) = 0",
    )

    op.drop_constraint("ck_ef_nombre_otro", "enfermedades_familiares", type_="check")
    op.create_check_constraint(
        "ck_ef_nombre_otro",
        "enfermedades_familiares",
        "enfermedad <> 'Otro' OR "
        "(nombre_otro IS NOT NULL AND btrim(nombre_otro) <> '')",
    )

    op.drop_constraint("ck_ef_portadores", "enfermedades_familiares", type_="check")
    op.create_check_constraint(
        "ck_ef_portadores",
        "enfermedades_familiares",
        "cardinality(portadores) >= 1 "
        "AND array_position(portadores, NULL) IS NULL "
        "AND portadores <@ ARRAY['Padre', 'Madre', 'Abuelos', "
        "'Tíos', 'Hermanos', 'Otros']::text[]",
    )


def downgrade() -> None:
    """Restaura las expresiones originales de las tres CHECK."""
    op.drop_constraint(
        "ck_ef_portadores", "enfermedades_familiares", type_="check"
    )
    op.create_check_constraint(
        "ck_ef_portadores",
        "enfermedades_familiares",
        "cardinality(portadores) >= 1",
    )

    op.drop_constraint("ck_ef_nombre_otro", "enfermedades_familiares", type_="check")
    op.create_check_constraint(
        "ck_ef_nombre_otro",
        "enfermedades_familiares",
        "enfermedad <> 'Otro' OR nombre_otro IS NOT NULL",
    )

    op.drop_constraint(
        "ck_actividades_fisicas_horas_por_semana",
        "actividades_fisicas",
        type_="check",
    )
    op.create_check_constraint(
        "ck_actividades_fisicas_horas_por_semana",
        "actividades_fisicas",
        "horas_por_semana >= 0",
    )
