"""Keep optional screen details available in a complete, script-free print view."""

import html


def render_disclosure(title, body, css_class):
    """Reuse owned, already-escaped body markup for screen and print presentations."""
    label = html.escape(title)
    return (f'<details class="{html.escape(css_class, quote=True)} screen-details"><summary>{label}</summary>'
            f'{body}</details><div class="print-details"><p class="disclosure-title">{label}</p>{body}</div>')
