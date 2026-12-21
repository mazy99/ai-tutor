"""Численный график вещественных функций. Только разрешённые операции."""

import ast
import re
import numpy as np
import plotly.graph_objects as go

OPS = {
    ast.Add: np.add,
    ast.Sub: np.subtract,
    ast.Mult: np.multiply,
    ast.Div: np.divide,
    ast.Pow: np.power,
}
FUN = dict(
    sin=np.sin,
    cos=np.cos,
    tan=np.tan,
    tg=np.tan,
    sqrt=np.sqrt,
    abs=np.abs,
    log=np.log,
    ln=np.log,
    exp=np.exp,
    log10=np.log10,
)


def compute(expr, x):
    if not 0 < len(expr) <= 140:
        raise ValueError("Введи выражение до 140 символов.")
    src = expr.lower().replace("х", "x").replace("²", "^2").replace("³", "^3")
    src = src.replace("π", "pi").replace("−", "-").replace("·", "*").replace("×", "*")
    src = re.sub(r"(?<=\d)\s*(?=x|pi|\()", "*", src.replace("^", "**"))
    if not re.fullmatch(r"[a-z0-9.+*/() -]+", src):
        raise ValueError("Используй обычную математическую запись, например 2*x^2 - 3.")
    try:
        root = ast.parse(src.strip(), mode="eval")
    except SyntaxError:
        raise ValueError("Проверь скобки и знаки операций.") from None

    def visit(n):
        if isinstance(n, ast.Name) and n.id in ("x", "pi", "e"):
            return dict(x=x, pi=np.pi, e=np.e)[n.id]
        if (
            isinstance(n, ast.Constant)
            and type(n.value) in (int, float)
            and np.isfinite(float(n.value))
        ):
            return np.float64(n.value)
        if isinstance(n, ast.UnaryOp) and type(n.op) in (ast.UAdd, ast.USub):
            v = visit(n.operand)
            return -v if isinstance(n.op, ast.USub) else v
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            return OPS[type(n.op)](visit(n.left), visit(n.right))
        if (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id in FUN
            and len(n.args) == 1
            and not n.keywords
        ):
            return FUN[n.func.id](visit(n.args[0]))
        raise ValueError(
            "Допустимы x, числа, pi, e, + - * / ^ и функции " + ", ".join(FUN)
        )

    with np.errstate(all="ignore"):
        y = np.broadcast_to(visit(root.body), x.shape).copy()
    y[~np.isfinite(y)] = np.nan
    if not np.isfinite(y).any():
        raise ValueError("Нет определённых значений на этом интервале.")
    return y


def figure(exprs, lo, hi):
    if not -1e6 <= lo < hi <= 1e6 or not 1 <= len(exprs) <= 4:
        raise ValueError(
            "Нужны 1–4 функции и возрастающие границы в пределах ±1 000 000."
        )
    x = np.linspace(lo, hi, 1001)
    fig = go.Figure()
    for expr, color in zip(exprs, ["#089c88", "#8662de", "#e27236", "#3185db"]):
        y = compute(expr, x)
        fig.add_scatter(
            x=x.tolist(),
            y=y.tolist(),
            name="y = " + expr,
            connectgaps=False,
            mode="lines",
            line=dict(width=3, color=color),
            hovertemplate="x = %{x:.4g}<br>y = %{y:.5g}<extra></extra>",
        )
    fig.update_layout(
        height=390,
        margin=dict(l=12, r=12, t=10, b=10),
        showlegend=True,
        legend=dict(orientation="h", y=-0.16),
        hovermode="x unified",
    )
    fig.update_xaxes(title="x", range=[lo, hi], zeroline=True)
    fig.update_yaxes(title="y", zeroline=True)
    return fig


def parse(text):
    if not re.search(r"график|постро[ий]", text, re.I) or "```" in text:
        return
    t = text.lower().replace("−", "-").replace("$", "")
    num = r"([+-]?\d+(?:\.\d+)?)"
    span = re.search(r"(?:от\s*|\[\s*)" + num + r"\s*(?:до|[,;])\s*" + num, t)
    if not span and re.search(r"интервал|отрезк|от\s+[-+\d]|\[", t):
        return
    bounds = list(map(float, span.groups())) if span else [-5.0, 5.0]
    if span:
        t = t[: span.start()] + t[span.end() :]
    t = re.sub(r"\b(?:[yу]|[fg]\(x\))\s*=", "@", t)
    if "@" not in t:
        return
    exprs = [
        re.split(r"[,;\n]|\s+[а-яё]{1,}", part.strip())[0].strip(" .?!")
        for part in t.split("@")[1:]
    ]
    return exprs, *bounds
