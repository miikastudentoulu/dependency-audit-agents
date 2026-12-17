from datetime import date

from flask import Flask, abort, jsonify, render_template_string, request
from flask.json import JSONEncoder
from werkzeug.utils import secure_filename

from filters import markdown_filter, time_filter
from images import make_thumbnail
from recipes import load_recipes, import_recipe

PAGE = """
<h1>Recipe box</h1>
{% for recipe in recipes %}
<h2>{{ recipe.title }}</h2>
<p>{{ recipe.minutes | cooking_time }}</p>
{{ recipe.steps | markdown }}
{% endfor %}
"""


class RecipeEncoder(JSONEncoder):
    def default(self, value):
        if isinstance(value, date):
            return value.isoformat()
        return super().default(value)


app = Flask(__name__)
app.json_encoder = RecipeEncoder
app.jinja_env.filters["markdown"] = markdown_filter
app.jinja_env.filters["cooking_time"] = time_filter


@app.get("/")
def index():
    return render_template_string(PAGE, recipes=load_recipes())


@app.get("/api/recipes")
def api_recipes():
    return jsonify(load_recipes())


@app.post("/api/import")
def api_import():
    url = request.form.get("url", "")
    if not url.startswith("https://"):
        abort(400)
    return jsonify(import_recipe(url))


@app.post("/api/photo")
def api_photo():
    photo = request.files["photo"]
    name = secure_filename(photo.filename)
    return jsonify(thumbnail=make_thumbnail(photo.stream, name))


if __name__ == "__main__":
    app.run()
