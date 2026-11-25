"""Синтаксический разбор учебного языка."""

from pathlib import Path

from lark import Lark, Tree, UnexpectedInput


class TranslationError(ValueError):
    """Ошибка во входной конфигурации."""


_PARSER = Lark.open(
    str(Path(__file__).with_name("language.lark")),
    parser="lalr",
    propagate_positions=True,
)


def parse(source: str) -> Tree:
    """Построить дерево разбора или сообщить положение ошибки."""
    try:
        return _PARSER.parse(source)
    except UnexpectedInput as error:
        context = error.get_context(source).rstrip()
        raise TranslationError(
            f"Синтаксическая ошибка: строка {error.line}, "
            f"столбец {error.column}\n{context}"
        ) from error
