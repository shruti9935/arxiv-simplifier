import pytest

from app.latex import clean


@pytest.mark.parametrize("raw, expected", [
    (r"Programa\c{c}\~ao Competitiva no Ensino M\'edio", "Programação Competitiva no Ensino Médio"),
    (r"C. Bal\'azs", "C. Balázs"),
    (r"Schr\"{o}dinger", "Schrödinger"),
    (r"Erd\H{o}s", "Erdős"),
    (r"Nov\'ak and {\v S}koda", "Novák and Škoda"),
    (r"S{\o}ren", "Søren"),
    (r"On $\lfloor p^c \rfloor$ and $\'e$", r"On $\lfloor p^c \rfloor$ and $\'e$"),
    ("Plain title", "Plain title"),
])
def test_clean(raw, expected):
    assert clean(raw) == expected
