from flask import Flask, request, jsonify
from datetime import datetime

app = Flask(__name__)

# 리스트 기반 저장소: [{"userName": str, "userId": int, "bestScore": int, "timeStamp": "YYYY-MM-DD"}]
users = []


def today_date():
    return datetime.now().date().isoformat()  # "YYYY-MM-DD"


@app.route("/", methods=["GET"])
def root():
    return jsonify({"ok": True, "usersCount": len(users)}), 200


# (디버그/확인용) 전체 사용자 원시 목록
@app.route("/api/users", methods=["GET"])
def list_users():
    return jsonify(users), 200


# 1) 랭크 데이터 조회
# 정렬 규칙: bestScore DESC, timeStamp ASC(먼저 달성한 기록 우선)
@app.route("/api/rank", methods=["GET"])
def get_rank():
    limit = request.args.get("limit", default=100, type=int)
    sorted_users = sorted(
        users,
        key=lambda u: (-u["bestScore"], u["timeStamp"])
    )
    return jsonify({"rank": sorted_users[:max(0, limit)]}), 200


# 2) 개인 최고기록 조회
@app.route("/api/users/<int:user_id>/best", methods=["GET"])
def get_user_best(user_id: int):
    user = next((u for u in users if u["userId"] == user_id), None)
    if user is None:
        return jsonify({"error": "User not found"}), 404
    return jsonify(user), 200


# 3) 개인 최고기록 갱신
# 요청(JSON): { "score": 317, "userName": "user3" }  # 신규 생성 시 userName 필요
# 응답(JSON): { "isHighestScore": true/false, "timeStamp": "YYYY-MM-DD", "bestScore": <서버 저장값> }
@app.route("/api/users/<int:user_id>/best", methods=["POST"])
def post_user_best(user_id: int):
    data = request.get_json(silent=True) or {}
    score = data.get("score") or data.get("bestScore")
    user_name = data.get("userName")

    if score is None:
        return jsonify({"error": "score is required"}), 400
    try:
        score = int(score)
    except (TypeError, ValueError):
        return jsonify({"error": "score must be an integer"}), 400
    if score < 0:
        return jsonify({"error": "score must be >= 0"}), 400

    # 사용자 검색(리스트 선형 탐색)
    user = next((u for u in users if u["userId"] == user_id), None)

    # 신규 사용자면 생성
    if user is None:
        if not user_name:
            user_name = f"user{user_id}"
        user = {
            "userName": user_name,
            "userId": user_id,
            "bestScore": 0,
            "timeStamp": today_date(),
        }
        users.append(user)

    # 최고기록 갱신 여부 판단
    if score > user["bestScore"]:
        user["bestScore"] = score
        user["timeStamp"] = today_date()
        return jsonify({
            "isHighestScore": True,
            "timeStamp": user["timeStamp"],
            "bestScore": user["bestScore"]
        }), 200

    # 동점 또는 낮은 점수: 갱신 없음
    return jsonify({
        "isHighestScore": False,
        "timeStamp": user["timeStamp"],
        "bestScore": user["bestScore"]
    }), 200


if __name__ == "__main__":
    # 도커/외부 접근 시 host=0.0.0.0 유지
    app.run(host="0.0.0.0", port=5000, debug=True)
