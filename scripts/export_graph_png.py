#!/usr/bin/env python3
"""Render the compiled LangGraphs (agent/graph.py) to docs/<name>.png, .svg and .mmd:
claims_graph (one claim line) and email_graph (claim email; each line runs claims_graph).

Draws from get_graph(), so the picture is always the graph that runs. Renders offline with Graphviz
(`brew install graphviz`); LangGraph's draw_mermaid_png would send the graph to a web service instead.

    uv run python scripts/export_graph_png.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agent.allocation import allocation_graph
from agent.graph import email_graph, graph
from agent.schemes import scheme_graph

MODEL_NODES = {"explain", "extract_claim"}  # every other node is plain code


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
    for name, compiled in {
        "claims_graph": graph,
        "email_graph": email_graph,
        "allocation_graph": allocation_graph,
        "scheme_graph": scheme_graph,
    }.items():
        g = compiled.get_graph()
        (out_dir / f"{name}.mmd").write_text(g.draw_mermaid())
        png = out_dir / f"{name}.png"
        dot = to_dot(g)
        subprocess.run(
            ["dot", "-Tpng", "-Gdpi=160", "-o", str(png)],
            input=dot,
            text=True,
            check=True,
        )
        # SVG for the architecture note (docs/architecture_note.html): sharp in print.
        subprocess.run(
            ["dot", "-Tsvg", "-o", str(png.with_suffix(".svg"))],
            input=dot,
            text=True,
            check=True,
        )
        # The screens show the same pictures; Vercel serves only public/, so copy them there.
        web = ROOT / "public" / "graphs" / f"{name}.png"
        web.parent.mkdir(exist_ok=True)
        web.write_bytes(png.read_bytes())
        print(f"Wrote {png}, {png.with_suffix('.mmd')} and {web.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
