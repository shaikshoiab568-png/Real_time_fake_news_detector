"""
app.py
------
Main Flask application for the Real-Time Fake News Detector & Live News Radar.
Serves the responsive web interface and provides real-time RESTful endpoints for:
- Claim fact-checking & corroboration
- Live breaking news streams with category filters
- Fast as-you-type linguistic & sensationalism analysis
- Real-time article extraction from URLs
"""

from flask import Flask, render_template, request, jsonify
from api_client import (
    check_news_with_api,
    fetch_live_headlines,
    extract_article_from_url,
    is_api_configured,
    get_api_config,
)
from utils import validate_input, normalize_result, analyze_text_in_realtime

# Initialize Flask application
app = Flask(__name__)


@app.route("/", methods=["GET"])
def index():
    """
    Renders the main web interface for the Real-Time Fake News Detector.
    Passes API configuration status to the template.
    """
    api_status = is_api_configured()
    return render_template("index.html", is_api_configured=api_status)


@app.route("/api/status", methods=["GET"])
def api_status():
    """
    Returns the current status of the external API configuration.
    """
    return jsonify({
        "configured": is_api_configured(),
        "message": "Connected" if is_api_configured() else "Not Configured"
    })


@app.route("/api/live-headlines", methods=["GET"])
def live_headlines():
    """
    Returns real-time breaking news headlines for the Live Radar feed.
    Query parameters:
        - category (str, optional): 'general', 'world', 'business', 'technology', 'science', 'health'
        - force (str, optional): 'true' to bypass in-memory cache
        - max (int, optional): number of headlines (default: 8)
    """
    category = request.args.get("category", "general").strip().lower()
    force_refresh = request.args.get("force", "false").lower() == "true"
    max_results = int(request.args.get("max", 8))

    result = fetch_live_headlines(category=category, max_results=max_results, force_refresh=force_refresh)
    return jsonify(result), 200


@app.route("/api/live-analyze", methods=["POST"])
def live_analyze():
    """
    Fast as-you-type linguistic, sensationalism, and clickbait analysis.
    Does not burn third-party API quotas.
    """
    data = request.get_json(silent=True) or {}
    text = data.get("text", "")
    metrics = analyze_text_in_realtime(text)
    return jsonify({
        "success": True,
        "metrics": metrics
    }), 200


@app.route("/api/extract-url", methods=["POST"])
def extract_url():
    """
    Extracts article title, body summary, and source metadata from a live web URL.
    """
    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()

    if not url:
        return jsonify({
            "success": False,
            "error": "Please provide a valid news article URL."
        }), 400

    extracted = extract_article_from_url(url)
    if not extracted.get("success"):
        return jsonify(extracted), 400

    return jsonify(extracted), 200


@app.route("/api/check", methods=["POST"])
def check_claim():
    """
    Endpoint to fact-check a news article, headline, or claim in real time.
    Accepts JSON payload or form-encoded data.
    """
    if request.is_json:
        data = request.get_json(silent=True) or {}
        news_text = data.get("news_text") or data.get("claim") or data.get("text") or data.get("query", "")
    else:
        news_text = request.form.get("news_text") or request.form.get("claim") or request.form.get("text") or request.form.get("query", "")

    # Step 1: Validate input
    is_valid, validation_error = validate_input(news_text)
    if not is_valid:
        return jsonify({
            "success": False,
            "error": validation_error,
            "status": "ERROR",
            "headline": "Validation Error",
            "description": validation_error
        }), 400

    # Step 2: Query external API
    api_raw_response = check_news_with_api(news_text)

    # Step 3: Normalize result into standard verdict format
    result = normalize_result(api_raw_response)

    return jsonify({
        "success": True,
        "result": result
    }), 200


if __name__ == "__main__":
    # Run development server on port 5000
    print("Starting Real-Time Fake News Detector Flask Server on http://127.0.0.1:5000 ...")
    app.run(host="127.0.0.1", port=5000, debug=True)

