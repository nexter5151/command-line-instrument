"""Проверки грамматики, вычислений и интерфейса CLI."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

from src.main import translate
from src.parser import TranslationError

_ROOT = Path(__file__).resolve().parents[1]


class TranslatorTests(unittest.TestCase):
    """Проверки синтаксиса варианта 4 и его вложенных конструкций."""

    def test_examples(self) -> None:
        """Переводить конфигурации из двух предметных областей."""
        examples = _ROOT / "examples"
        weather = translate((examples / "weather_station.conf").read_text())
        library = translate((examples / "library.conf").read_text())
        self.assertEqual(yaml.safe_load(weather), {
            "station": "Северная",
            "sampling": {
                "interval": 8,
                "thresholds": {"minimum": -40, "maximum": 65.5},
            },
            "archive": {"channel_code": ord("T")},
        })
        lending = yaml.safe_load(library)["lending"]
        self.assertEqual(lending, {
            "days": 21,
            "renewal_days": 19,
            "desk": {"name": "Абонемент", "code": ord("К")},
        })

    def test_nested_values(self) -> None:
        """Сохранять словари, пустой словарь и экранированные строки."""
        source = (
            'def pow = 2.; @{ _x = ^[pow 1 +]; '
            'map = ^[@{ empty = @{}; label = "a\\\"b"; }]; }'
        )
        self.assertEqual(yaml.safe_load(translate(source)), {
            "_x": 3, "map": {"empty": {}, "label": 'a"b'},
        })

    def test_invalid_syntax(self) -> None:
        """Сообщать позицию для нарушений грамматики."""
        for source in (
            '@{ x = 1.;',
            '@{ X = 1.; }',
            '@{ x = 1; }',
            '@{ x = "строка" }',
            '/# комментарий без конца',
            'defx = 1.; @{}',
        ):
            with self.subTest(source=source):
                with self.assertRaisesRegex(
                    TranslationError, "строка.*столбец"
                ):
                    translate(source)

    def test_invalid_values(self) -> None:
        """Отклонять некорректные выражения и повторные имена."""
        cases = {
            '^[missing]': 'неизвестная константа',
            '^[1 +]': 'недостаточно операндов',
            '^[1 2]': 'одно значение',
            '^["ab" ord()]': 'недопустимые операнды',
            'def x = 1.; def x = 2.; @{}': 'повторное имя',
            '@{ x = 1.; x = 2.; }': 'повторное имя',
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                with self.assertRaisesRegex(TranslationError, expected):
                    translate(source)

    def test_cli_writes_yaml_and_preserves_it_on_syntax_error(self) -> None:
        """Проверять stdin, файл результата и диагностику через CLI."""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "output.yaml"
            command = [sys.executable, "-m", "src.main", "-o", str(output)]
            good = _run(command, '@{ value = 2.5; }')
            self.assertEqual(good.returncode, 0, good.stderr)
            before = output.read_text(encoding="utf-8")
            self.assertEqual(yaml.safe_load(before), {"value": 2.5})
            bad = _run(command, '@{ value = ; }')
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("Синтаксическая ошибка", bad.stderr)
            self.assertEqual(output.read_text(encoding="utf-8"), before)


def _run(command: list[str], source: str) -> subprocess.CompletedProcess:
    """Запустить CLI из корня проекта и сохранить его вывод."""
    return subprocess.run(
        command, input=source, cwd=_ROOT, capture_output=True, text=True,
        encoding="utf-8", check=False,
    )
