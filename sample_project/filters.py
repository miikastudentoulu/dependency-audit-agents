import markdown
from jinja2 import Markup, contextfilter


def markdown_filter(text):
    return Markup(markdown.markdown(text))


@contextfilter
def time_filter(context, minutes):
    unit = context.get("unit", "min")
    return f"{minutes} {unit}"
