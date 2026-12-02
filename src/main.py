"""CLI для преобразования учебной конфигурации в YAML."""

import argparse
import sys
from decimal import Decimal
from pathlib import Path

import yaml

from src.evaluator import evaluate
from src.parser import TranslationError, parse


class ConfigDumper(yaml.SafeDumper):
    """Сериализация YAML с поддержкой Decimal."""


def _represent_number(dumper: ConfigDumper, value: Decimal) -> yaml.Node:
    """Записать десятичное число без преобразования во float."""
    text = str(value)
    if "." not in text and "E" not in text:
        text += ".0"
    return dumper.represent_scalar("tag:yaml.org,2002:float", text)


ConfigDumper.add_representer(Decimal, _represent_number)


def translate(source: str) -> str:
    """Разобрать исходный текст, вычислить константы и сформировать YAML."""
    return yaml.dump(
        evaluate(parse(source)),
        Dumper=ConfigDumper,
        allow_unicode=True,
        sort_keys=False,
    )


def main() -> int:
    """Прочитать stdin и записать результат по аргументу --output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "-o", "--output", required=True, type=Path, help="Путь к файлу YAML"
    )
    args = parser.parse_args()
    try:
        output = translate(sys.stdin.read())
        args.output.write_text(output, encoding="utf-8")
    except RecursionError:
        print("Слишком глубокая вложенность конфигурации", file=sys.stderr)
        return 1
    except (TranslationError, OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
