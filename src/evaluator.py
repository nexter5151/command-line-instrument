"""Вычисление значений и констант дерева разбора."""

import json
import operator
from decimal import Decimal, DecimalException

from lark import Tree

from src.parser import TranslationError

_UNARY_ARITY = 1
_BINARY_ARITY = 2
_OPERATIONS = {
    "add": (_BINARY_ARITY, operator.add),
    "subtract": (_BINARY_ARITY, operator.sub),
    "power": (_BINARY_ARITY, operator.pow),
    "ordinal": (_UNARY_ARITY, ord),
}


def evaluate(tree: Tree) -> object:
    """Вычислить объявления в порядке записи и вернуть корневое значение."""
    constants = {}
    *definitions, root = tree.children
    for definition in definitions:
        name, node = definition.children
        _store(constants, str(name), node, constants)
    return _value(root, constants)


def _store(target: dict, name: str, node: Tree, constants: dict) -> None:
    """Добавить уникальное имя и вычисленное значение."""
    if name in target:
        raise _error(node, f"повторное имя {name!r}")
    target[name] = _value(node, constants)


def _value(node: Tree, constants: dict) -> object:
    """Вычислить узел значения с доступом к константам."""
    if node.data == "number":
        return Decimal(str(node.children[0]))
    if node.data == "string":
        try:
            return json.loads(str(node.children[0]))
        except ValueError as error:
            raise _error(node, "недопустимая строка") from error
    if node.data == "reference":
        name = str(node.children[0])
        if name not in constants:
            raise _error(node, f"неизвестная константа {name!r}")
        return constants[name]
    if node.data == "expression":
        return _expression(node, constants)
    result = {}
    for entry in node.children:
        name, child = entry.children
        _store(result, str(name), child, constants)
    return result


def _expression(node: Tree, constants: dict) -> object:
    """Вычислить постфиксное выражение через стек."""
    stack = []
    for item in node.children:
        if item.data in _OPERATIONS:
            _apply(item, stack)
        else:
            stack.append(_value(item, constants))
    if len(stack) != _UNARY_ARITY:
        raise _error(node, "выражение должно дать одно значение")
    return stack.pop()


def _apply(node: Tree, stack: list) -> None:
    """Снять операнды, проверить типы и сохранить результат операции."""
    arity, operation = _OPERATIONS[node.data]
    if len(stack) < arity:
        raise _error(node, "недостаточно операндов")
    operands = stack[-arity:]
    del stack[-arity:]
    try:
        if operation is ord:
            result = Decimal(ord(operands[0]))
        else:
            if not all(isinstance(value, Decimal) for value in operands):
                raise TypeError
            result = operation(*operands)
    except (TypeError, DecimalException) as error:
        raise _error(node, "недопустимые операнды") from error
    stack.append(result)


def _error(node: Tree, message: str) -> TranslationError:
    """Привязать ошибку вычисления к исходному тексту."""
    return TranslationError(
        f"Строка {node.meta.line}, столбец {node.meta.column}: {message}"
    )
