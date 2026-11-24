#!/usr/bin/env python3
"""Render the compiled LangGraph (agent/graph.py) to docs/claims_graph.png and docs/claims_graph.mmd.

Draws from graph.get_graph(), so the picture is always the graph that runs. Renders offline with Graphviz
(`brew install graphviz`); LangGraph's draw_mermaid_png would send the graph to a web service instead.

    uv run python scripts/export_graph_png.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent.graph import graph

MODEL_NODES = {"explain"}  # every other node is plain code


def to_dot(g) -> str:
    lines = [
        "digraph G {",
        '  rankdir=TB; nodesep=0.3; ranksep=0.5; fontname="Helvetica";',
        (
            '  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, '
            'fillcolor="#e8eefc", color="#3b5bdb"];'
        ),
        '  edge [color="#5a6078", arrowsize=0.7];',
    ]
    for node_id in g.nodes:
        if node_id in ("__start__", "__end__"):
            label = node_id.strip("_").upper()
            lines.append(
                f'  "{node_id}" [label="{label}", shape=oval, fillcolor="#1b2033", fontcolor="white"];'
            )
        elif node_id in MODEL_NODES:
            lines.append(
                f'  "{node_id}" [label="{node_id}\\nMODEL", fillcolor="#fff3d6", color="#b07800"];'
            )
        else:
            lines.append(f'  "{node_id}" [label="{node_id}\\ncode"];')
    for e in g.edges:
        style = ' [style="dashed"]' if e.conditional else ""
        lines.append(f'  "{e.source}" -> "{e.target}"{style};')
    lines.append("}")
    return "\n".join(lines)


def main(out_dir: Path = ROOT / "docs"):
    g = graph.get_graph()
    (out_dir / "claims_graph.mmd").write_text(g.draw_mermaid())
    png = out_dir / "claims_graph.png"
    subprocess.run(
        ["dot", "-Tpng", "-Gdpi=160", "-o", str(png)],
        input=to_dot(g),
        text=True,
        check=True,
    )
    print(f"Wrote {png} and {png.with_suffix('.mmd')}")


if __name__ == "__main__":
    main()
