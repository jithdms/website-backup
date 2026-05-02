from flask import Flask, render_template, redirect, url_for, request, session, jsonify, send_from_directory
from db import get_connection
import pymysql
import bcrypt
import os
from werkzeug.utils import secure_filename
from flask import session
import base64
from os.path import dirname, abspath, normpath
from flask import Flask, render_template, session, send_from_directory
from flask import Response
from flask import send_from_directory
from flask import render_template_string
from flask import redirect, url_for, render_template, session

# 앱 최상단에
BASE_DIR = dirname(abspath(__file__))     # 예: 'F:/combo-team'
LOGS_DIR = os.path.join(BASE_DIR, 'logs') # 'F:/combo-team/logs'

app = Flask(__name__)
app.secret_key = 'my_super_secret_key_123'  # 고정된 키로 바꿔!

from flask import redirect, url_for, session, abort

@app.route('/admin')
def admin_page():
    if not session.get('user_id'):
        return redirect(url_for('login'))

    if not session.get('is_admin'):
        abort(403)

    # 🎯 2단계 FLAG 표시 조건 (예시: combo-admin 계정이고 아직 안 푼 경우)
    flag = None
    if session.get('user') == 'admin':  # 또는 session['user'] == 'combo-admin' 등
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT 1
                FROM user_problem_status ups
                JOIN problems p ON p.id = ups.problem_id
                WHERE p.stage = 2 AND ups.user_id = %s AND ups.is_solved = TRUE
            """, (session['user_id'],))
            solved = cursor.fetchone()
        conn.close()

        if not solved:
            flag = 'FLAG{admin_login_bypass}'  # 원하는 플래그로 변경

    # 원래 관리자 데이터 조회
    users = get_all_users()
    problems = get_all_problems()
    logs = get_all_logs()
    uploads = get_all_uploads()
    notes = get_all_notes()

    return render_template(
        'admin.html',
        users=users,
        problems=problems,
        logs=logs,
        uploads=uploads,
        notes=notes,
        flag=flag  # ✅ 템플릿으로 전달
    )

@app.route('/story/ending')
def story_ending():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('story_ending.html')

@app.route('/final-game')
def final_game():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('final_game.html')

@app.route('/final-ending')
def final_ending():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('final_ending.html')


# 업로드 폴더 설정
UPLOAD_FOLDER = 'static/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

from flask import render_template, session
from db import get_connection

def get_problem_list_from_db():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, stage, title, objective, locked FROM problems ORDER BY stage ASC")
            problems = cursor.fetchall()
        return problems
    finally:
        conn.close()

@app.route("/problems")
def problems_page():
    if 'user' not in session:
        return redirect(url_for('login'))

    user_id = session.get('user_id')
    conn = get_connection()
    with conn.cursor(pymysql.cursors.DictCursor) as cursor:
        cursor.execute("SELECT * FROM problems ORDER BY stage ASC")
        problems = cursor.fetchall()

        # 사용자가 푼 문제 단계 확인
        cursor.execute("""
            SELECT p.stage
            FROM user_problem_status ups
            JOIN problems p ON ups.problem_id = p.id
            WHERE ups.user_id = %s AND ups.is_solved = TRUE AND p.stage BETWEEN 1 AND 5
        """, (user_id,))
        solved_stages = {int(row['stage']) for row in cursor.fetchall()}

    conn.close()

    # ✅ 1~5단계 전부 풀었으면 바로 스토리 엔딩으로 이동
    if solved_stages == {1, 2, 3, 4, 5}:
        return redirect(url_for('story_ending'))

    # 그렇지 않으면 원래처럼 문제 리스트 렌더링
    return render_template("problem_list.html", problems=problems, all_cleared=False)

# ------------------------
# 문제 관리자 페이지로 이동
# ------------------------
@app.route('/problem-admin')
def problem_admin():
    if 'user' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))  # 또는 return '권한 없음', 403

    conn = get_connection()
    with conn.cursor(pymysql.cursors.DictCursor) as cursor:
        cursor.execute("SELECT * FROM users")
        users = cursor.fetchall()

        cursor.execute("""
            SELECT p.image_path, u.username 
            FROM posts p 
            JOIN users u ON p.user_id = u.id 
            WHERE p.image_path IS NOT NULL
        """)
        uploads = cursor.fetchall()

        cursor.execute("SELECT * FROM admin_notes ORDER BY created_at DESC")
        notes = cursor.fetchall()

        cursor.execute("SELECT * FROM problems ORDER BY stage ASC")
        problems = cursor.fetchall()

        cursor.execute("SELECT * FROM logs ORDER BY time DESC")
        logs = cursor.fetchall()

    conn.close()

    return render_template(
        'problem-admin.html',
        users=users,
        uploads=uploads,
        notes=notes,
        problems=problems,
        logs=logs,
        is_admin=session['user'] == 'admin'
    )

@app.route('/admin/save-note', methods=['POST'])
def save_admin_note():
    if 'user' not in session or session['user'] != 'admin':
        return '권한 없음', 403

    note = request.form.get('note', '').strip()
    if not note:
        return '내용 없음', 400

    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute("INSERT INTO admin_notes (note) VALUES (%s)", (note,))
        conn.commit()
        return '', 200
    except Exception as e:
        return f'Error: {e}', 500
    finally:
        conn.close()

@app.route('/admin/edit-note', methods=['POST'])
def edit_admin_note():
    # 관리자 권한 확인
    if 'user' not in session or session['user'] != 'admin':
        return 'Unauthorized', 401

    note_id = request.form.get('id')
    new_content = request.form.get('note')

    if not note_id or not new_content:
        return 'Invalid input', 400

    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            sql = "UPDATE admin_notes SET note=%s WHERE id=%s"
            cursor.execute(sql, (new_content, note_id))
        conn.commit()
        return 'OK', 200
    except Exception as e:
        conn.rollback()
        return f'Error: {e}', 500
    finally:
        conn.close()

@app.route('/story')
def story():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('story.html')

@app.route('/admin/delete-note', methods=['POST'])
def delete_admin_note():
    if 'user' not in session or session['user'] != 'admin':
        return 'Unauthorized', 401

    note_id = request.form.get('id')

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            sql = "DELETE FROM admin_notes WHERE id=%s"
            cursor.execute(sql, (note_id,))
        conn.commit()
        return 'OK', 200
    except Exception as e:
        conn.rollback()
        return f'Error: {e}', 500
    finally:
        conn.close()
        
@app.route('/index.html')
def sns_main():
    return render_template('index.html')



# ------------------------
# 홈 → 로그인 리다이렉트
# ------------------------
# @app.before_request
# def require_login():
#     public_endpoints = (
#         'login', 'register', 'static',
#         'robots_txt', 'serve_flag8', 'home', 'sns_main'
#     )

#     if request.endpoint not in public_endpoints and 'user' not in session:
#         return redirect(url_for('login'))

# @app.route('/')
# def show_root():
#     files = os.listdir('.')
#     return '<br>'.join(files)


@app.route('/sns-admin')
def sns_admin():
    if 'sns_user' not in session:
        return redirect(url_for('sns_login'))

    if not session.get('sns_is_admin'):
        return redirect(url_for('show_index'))

    # 🎯 플래그 조건 확인
    flag_admin = None
    if session['sns_user'] == 'combo-admin' and session.get('sns_is_admin'):
        if 'user_id' in session:
            conn2 = get_connection()
            with conn2.cursor(pymysql.cursors.DictCursor) as cursor2:
                cursor2.execute("""
                    SELECT 1 FROM user_problem_status ups
                    JOIN problems p ON p.id = ups.problem_id
                    WHERE p.stage = 2 AND ups.user_id = %s AND ups.is_solved = TRUE
                """, (session['user_id'],))
                solved = cursor2.fetchone()
            conn2.close()

            if not solved:
                flag_admin = 'FLAG{admin_login_bypass}'

    # 관리자만 접근
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("""
            SELECT id, userid AS username, created_at
            FROM SNS_users ORDER BY id
        """)
        users = cursor.fetchall()

        cursor.execute("""
            SELECT p.id, p.content, p.image_path, p.created_at,
                   u.userid AS username
            FROM posts p
            LEFT JOIN SNS_users u ON p.user_id = u.id
            ORDER BY p.created_at DESC
        """)
        posts = cursor.fetchall()

    conn.close()

    return render_template('sns-admin.html', users=users, posts=posts, flag_admin=flag_admin)



@app.route('/mypage')
def mypage():
    if 'sns_user' not in session:
        return redirect(url_for('sns_login'))

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM sns_users WHERE userid = %s", (session['sns_user'],))
        user = cursor.fetchone()
        if not user:
            conn.close()
            return redirect(url_for('sns_login'))

        user_id = user['id']

        cursor.execute("""
            SELECT image_path FROM posts
            WHERE user_id = %s AND image_path IS NOT NULL
            ORDER BY created_at DESC
        """, (user_id,))
        posts = cursor.fetchall()

        cursor.execute("SELECT COUNT(*) AS cnt FROM favorites WHERE friend_id = %s", (user_id,))
        follower_count = cursor.fetchone()['cnt']
        cursor.execute("SELECT COUNT(*) AS cnt FROM favorites WHERE user_id = %s", (user_id,))
        following_count = cursor.fetchone()['cnt']

    conn.close()

    return render_template('mypage.html',
        username=user['userid'],
        realname=user['userid'],
        profile_image='/static/img/user1.png',
        posts=posts,
        follower_count=follower_count,
        following_count=following_count,
        session_user=session.get('sns_user')
    )

@app.route('/user/<username>')
def user_profile(username):
    # ✅ combo-admin 또는 admin이라면 어떤 플래그도 표시하지 않음
    if session.get('sns_user') in ['combo-admin', 'admin'] or username in ['combo-admin', 'admin']:
        solved_flag = None
    else:
        # ✅ 조건이 충족되었을 때만 플래그 표시
        solved_flag = session.pop('solved_flag', None)

        # ✅ IDOR 조건 충족 시 플래그를 세션에 저장하고 한 번 리다이렉트
        if (
            'sns_user' in session and
            session['sns_user'] != username and
            username == 'victim' and
            request.cookies.get('X-IDOR-Exploit') == 'true' and
            solved_flag is None
        ):
            session['solved_flag'] = 'FLAG{unauthorized_user_data_access}'
            return redirect(url_for('user_profile', username=username))
        
    # ✅ 유저 정보 조회
    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM sns_users WHERE userid = %s", (username,))
        user = cursor.fetchone()
        if not user:
            conn.close()
            return "사용자를 찾을 수 없습니다.", 404

        user_id = user['id']

        cursor.execute("""
            SELECT image_path FROM posts
            WHERE user_id = %s AND image_path IS NOT NULL
            ORDER BY created_at DESC
        """, (user_id,))
        posts = cursor.fetchall()

        cursor.execute("SELECT COUNT(*) AS cnt FROM favorites WHERE friend_id = %s", (user_id,))
        follower_count = cursor.fetchone()['cnt']
        cursor.execute("SELECT COUNT(*) AS cnt FROM favorites WHERE user_id = %s", (user_id,))
        following_count = cursor.fetchone()['cnt']

        is_following = False
        if 'sns_user' in session and session['sns_user'] != username:
            cursor.execute("SELECT id FROM sns_users WHERE userid = %s", (session['sns_user'],))
            me = cursor.fetchone()
            if me:
                cursor.execute("""
                    SELECT 1 FROM sns_follows 
                    WHERE follower_id = %s AND following_id = %s
                """, (me['id'], user_id))
                is_following = cursor.fetchone() is not None

    conn.close()

    return render_template('mypage.html',
        username=user['userid'],
        realname=user['userid'],
        profile_image='/static/img/user1.png',
        posts=posts,
        follower_count=follower_count,
        following_count=following_count,
        session_user=session.get('sns_user'),
        is_following=is_following,
        solved_flag=solved_flag  # ✅ 플래그 전달
    )


@app.route('/admin/edit-problem', methods=['POST'])
def edit_problem():
    if 'user' not in session or session['user'] != 'admin':
        return 'Unauthorized', 401

    stage = request.form.get('stage')
    if not stage:
        return 'Missing stage', 400

    # 수정 가능한 필드 목록
    editable_fields = ['title', 'objective', 'description', 'image_url']
    updates = []
    params = []

    for field in editable_fields:
        value = request.form.get(field)
        if value is not None:
            updates.append(f"{field} = %s")
            params.append(value)

    if not updates:
        return 'No valid fields to update', 400

    params.append(stage)

    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(f"""
                UPDATE problems
                SET {', '.join(updates)}
                WHERE stage = %s
            """, params)
        conn.commit()
        return 'OK', 200
    except Exception as e:
        conn.rollback()
        print("🔥 수정 실패:", e)
        return f'Error: {e}', 500
    finally:
        conn.close()

@app.route('/admin/delete-problem', methods=['POST'])
def delete_problem():
    if 'user' not in session or session['user'] != 'admin':
        return 'Unauthorized', 401

    stage = request.form.get('stage')
    if not stage:
        return 'Missing stage', 400

    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM problems WHERE stage = %s", (stage,))
        conn.commit()
        return 'OK', 200
    except Exception as e:
        conn.rollback()
        print("🔥 문제 삭제 실패:", e)
        return f'Error: {e}', 500
    finally:
        conn.close()

# ------------------------
# 인덱스 페이지 (게시글 출력)
# ------------------------
@app.route('/index')
def show_index():
    if 'sns_user' not in session:
        return redirect(url_for('sns_login'))
    if 'user_id' not in session:
        return redirect(url_for('login'))

    search_query = request.args.get('q', '').strip()
    sns_user = session['sns_user']
    owner_user_id = session['user_id']

    # ✅ XSS 플래그 1회용
    xss_flag = session.pop('xss_flag', None)

    # ✅ 2단계 FLAG 표시 조건: combo-admin + 아직 안 풀었을 때만
    flag_admin = None
    if sns_user == 'combo-admin' and session.get('sns_is_admin'):
        if 'user_id' in session:
            conn2 = get_connection()
            with conn2.cursor(pymysql.cursors.DictCursor) as cursor2:
                cursor2.execute("""
                    SELECT 1
                    FROM user_problem_status ups
                    JOIN problems p ON ups.problem_id = p.id
                    WHERE p.stage = 2 AND ups.user_id = %s AND ups.is_solved = TRUE
                """, (session['user_id'],))
                solved = cursor2.fetchone()
            conn2.close()

            if not solved:
                flag_admin = 'FLAG{admin_login_bypass}'

    conn = get_connection()
    with conn.cursor(pymysql.cursors.DictCursor) as cursor:
        # 🔍 게시글 불러오기 (공용 게시물 + 내 게시물)
        if search_query:
            cursor.execute("""
                SELECT p.id, p.content, p.image_path, p.created_at,
                       u.userid AS username
                FROM posts p
                LEFT JOIN sns_users u ON p.user_id = u.id
                WHERE (p.content LIKE %s OR u.userid LIKE %s)
                  AND (p.owner_user_id IS NULL OR p.owner_user_id = %s)
                ORDER BY p.created_at DESC
            """, ('%' + search_query + '%', '%' + search_query + '%', owner_user_id))
        else:
            cursor.execute("""
                SELECT p.id, p.content, p.image_path, p.created_at,
                       u.userid AS username
                FROM posts p
                LEFT JOIN sns_users u ON p.user_id = u.id
                WHERE p.owner_user_id IS NULL OR p.owner_user_id = %s
                ORDER BY p.created_at DESC
            """, (owner_user_id,))
        
        posts = cursor.fetchall()

        # 🔍 댓글 불러오기
        for post in posts:
            cursor.execute("""
                SELECT c.content, u.userid AS username
                FROM comments c
                JOIN sns_users u ON c.user_id = u.id
                WHERE c.post_id = %s
                ORDER BY c.created_at ASC
            """, (post['id'],))
            post['comments'] = cursor.fetchall()

        # 🔍 즐겨찾기 목록
        cursor.execute("""
            SELECT u.userid AS username
            FROM favorites f
            JOIN sns_users u ON f.friend_id = u.id
            WHERE f.user_id = (
                SELECT id FROM sns_users WHERE userid = %s
            )
        """, (sns_user,))
        favorites = cursor.fetchall()

    conn.close()

    return render_template(
        'index.html',
        posts=posts,
        favorites=favorites,
        flag_admin=flag_admin,
        xss_flag=xss_flag
    )


@app.route('/simulate-bot')
def simulate_bot():
    url = request.args.get('url')
    if not url:
        return 'URL 필요', 400

    import requests
    try:
        r = requests.get(url, headers={
            'User-Agent': 'AdminBot'
        }, timeout=5)  # 실제 세션 쿠키는 생략 가능
        return f"✅ 봇이 {url} 방문 완료\n\n응답: {r.text[:300]}"
    except Exception as e:
        return f"⛔ 봇 방문 실패: {e}", 500



# ------------------------
# 업로드 페이지 라우트(6단계 관련)
# ------------------------
@app.route("/sns-upload.html")
def sns_upload():
    return render_template("sns-upload.html")

@app.route("/sns-upload-image.html")
def sns_upload_image():
    return render_template("sns-upload-image.html")


# 이미지 업로드 API
@app.route("/api/posts/image", methods=['POST'])
def upload_image_post():
    if 'sns_user' not in session:
        return jsonify({'error': '로그인 필요'}), 401

    if 'user_id' not in session:
        return jsonify({'error': '문제 사용자 세션 없음'}), 401

    image = request.files.get('image')
    content = request.form.get('content', '').strip()
    if not image or not content:
        return jsonify({'error': '이미지와 내용 필요'}), 400

    filename = secure_filename(image.filename)
    path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    image.save(path)
    image_url = '/' + path.replace('\\', '/')

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM sns_users WHERE userid = %s", (session['sns_user'],))
        user = cursor.fetchone()
        if not user:
            conn.close()
            return jsonify({'error': 'SNS 유저 정보 없음'}), 404

        cursor.execute(
            "INSERT INTO posts (user_id, content, image_path, owner_user_id) VALUES (%s, %s, %s, %s)",
            (user['id'], content, image_url, session['user_id'])
        )
        conn.commit()
    conn.close()

    return redirect(url_for('show_index'))


# 텍스트 게시물 업로드 API (SNS 전용으로 수정됨)
@app.route('/api/posts', methods=['POST'])
def create_post():
    if 'sns_user' not in session:
        return jsonify({'error': '로그인 필요'}), 401

    if 'user_id' not in session:
        return jsonify({'error': '문제 사용자 세션 없음'}), 401

    content = request.json.get('content', '').strip()
    if not content:
        return jsonify({'error': '내용이 비어 있습니다.'}), 400

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM sns_users WHERE userid = %s", (session['sns_user'],))
        user = cursor.fetchone()
        if not user:
            conn.close()
            return jsonify({'error': '유저 없음'}), 404

        cursor.execute(
            "INSERT INTO posts (user_id, content, image_path, owner_user_id) VALUES (%s, %s, NULL, %s)",
            (user['id'], content, session['user_id'])
        )
        conn.commit()
    conn.close()

    return jsonify({'message': '게시물 업로드 완료'}), 201



#팔로우
@app.route('/api/follow/<username>', methods=['POST', 'DELETE'])
def toggle_follow(username):
    if 'sns_user' not in session:
        return jsonify({'error': '로그인 필요'}), 401

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM sns_users WHERE userid = %s", (username,))
        target = cursor.fetchone()
        cursor.execute("SELECT id FROM sns_users WHERE userid = %s", (session['sns_user'],))
        me = cursor.fetchone()

        if not target or not me:
            conn.close()
            return jsonify({'error': '사용자 정보 오류'}), 404

        if me['id'] == target['id']:
            conn.close()
            return jsonify({'error': '자기 자신은 팔로우할 수 없습니다.'}), 400

        if request.method == 'POST':
            try:
                cursor.execute("""
                    INSERT INTO sns_follows (follower_id, following_id)
                    VALUES (%s, %s)
                """, (me['id'], target['id']))
            except:
                pass  # 이미 팔로우 중일 경우 무시
        else:
            cursor.execute("""
                DELETE FROM sns_follows
                WHERE follower_id = %s AND following_id = %s
            """, (me['id'], target['id']))

        conn.commit()

        # 팔로워/팔로잉 수 계산 (대상 기준)
        cursor.execute("SELECT COUNT(*) AS cnt FROM sns_follows WHERE following_id = %s", (target['id'],))
        follower_count = cursor.fetchone()['cnt']
        cursor.execute("SELECT COUNT(*) AS cnt FROM sns_follows WHERE follower_id = %s", (target['id'],))
        following_count = cursor.fetchone()['cnt']

    conn.close()
    return jsonify({
        'status': 'ok',
        'follower_count': follower_count,
        'following_count': following_count
    })




# 마이페이지 설정(일반 사용자)
@app.route('/api/settings', methods=['POST'])
def update_user_settings():
    if 'user' not in session:
        return jsonify({'status': 'error', 'message': '로그인 필요'}), 401

    data = request.get_json()
    new_username = data.get('new_username', '').strip()
    new_password = data.get('new_password', '').strip()

    if not new_username and not new_password:
        return jsonify({'status': 'error', 'message': '변경할 정보가 없습니다.'}), 400

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM users WHERE username = %s", (session['user'],))
        user = cursor.fetchone()
        if not user:
            return jsonify({'status': 'error', 'message': '유저 없음'}), 404

        updates = []
        params = []

        if new_username:
            updates.append("username = %s")
            params.append(new_username)
        if new_password:
            hashed_pw = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
            updates.append("password = %s")
            params.append(hashed_pw)

        params.append(user['id'])
        cursor.execute(f"""
            UPDATE users SET {', '.join(updates)} WHERE id = %s
        """, params)

        if new_username:
            session['user'] = new_username

        conn.commit()

    conn.close()
    return jsonify({'status': 'ok'})


# 마이페이지 설정(SNS 사용자)
@app.route('/api/sns/settings', methods=['POST'])
def update_sns_user_settings():
    if 'sns_user' not in session:
        return jsonify({'status': 'error', 'message': '로그인 필요'}), 401

    data = request.get_json()
    new_username = data.get('new_username', '').strip()
    new_password = data.get('new_password', '').strip()

    if not new_username and not new_password:
        return jsonify({'status': 'error', 'message': '변경할 정보가 없습니다.'}), 400

    # 🔐 필터링: XSS 관련 키워드 차단
    dangerous_patterns = ['<script', '</script', 'onerror', 'onload', 'javascript:']
    for pattern in dangerous_patterns:
        if pattern in new_username.lower():
            return jsonify({'status': 'error', 'message': '금지된 문자열이 포함되어 있습니다.'}), 400

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM sns_users WHERE userid = %s", (session['sns_user'],))
        user = cursor.fetchone()
        if not user:
            conn.close()
            return jsonify({'status': 'error', 'message': '유저 없음'}), 404

        updates = []
        params = []

        if new_username:
            updates.append("userid = %s")
            params.append(new_username)
        if new_password:
            hashed_pw = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
            updates.append("password = %s")
            params.append(hashed_pw)

        params.append(user['id'])

        cursor.execute(f"""
            UPDATE sns_users SET {', '.join(updates)} WHERE id = %s
        """, params)

        if new_username:
            session['sns_user'] = new_username

        conn.commit()
    conn.close()

    
    return jsonify({'status': 'ok'})




# 즐겨찾기 (SNS 전용)
@app.route('/api/favorite/<username>', methods=['POST'])
def toggle_favorite(username):
    if 'sns_user' not in session:
        return jsonify({'status': 'error', 'message': '로그인 필요'}), 401

    if 'user_id' not in session:
        return jsonify({'status': 'error', 'message': '문제 사용자 세션 없음'}), 401

    conn = get_connection()
    with conn.cursor() as cursor:
        # 로그인한 SNS 유저
        cursor.execute("SELECT id FROM sns_users WHERE userid = %s", (session['sns_user'],))
        me = cursor.fetchone()
        if not me:
            conn.close()
            return jsonify({'status': 'error', 'message': '사용자 정보 오류'}), 404

        # 대상 유저
        cursor.execute("SELECT id FROM sns_users WHERE userid = %s", (username,))
        target = cursor.fetchone()
        if not target:
            conn.close()
            return jsonify({'status': 'error', 'message': '대상 사용자 없음'}), 404

        if me['id'] == target['id']:
            conn.close()
            return jsonify({'status': 'error', 'message': '자기 자신은 즐겨찾기할 수 없습니다.'}), 400

        # 즐겨찾기 존재 여부 확인
        cursor.execute("""
            SELECT 1 FROM favorites
            WHERE user_id = %s AND friend_id = %s AND owner_user_id = %s
        """, (me['id'], target['id'], session['user_id']))
        exists = cursor.fetchone()

        if exists:
            cursor.execute("""
                DELETE FROM favorites
                WHERE user_id = %s AND friend_id = %s AND owner_user_id = %s
            """, (me['id'], target['id'], session['user_id']))
            conn.commit()
            status = 'removed'
            message = f'@{username} 님의 즐겨찾기가 해제되었습니다.'
        else:
            cursor.execute("""
                INSERT INTO favorites (user_id, friend_id, owner_user_id)
                VALUES (%s, %s, %s)
            """, (me['id'], target['id'], session['user_id']))
            conn.commit()
            status = 'added'
            message = f'@{username} 님이 즐겨찾기에 추가되었습니다.'

    conn.close()
    return jsonify({'status': status, 'message': message})




# ------------------------
# 회원가입
# ------------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        again_password = request.form.get('again_password')

        if password != again_password:
            return render_template('register.html', error="비밀번호가 일치하지 않습니다.")

        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id FROM users WHERE email = %s OR username = %s",
                (email, username)
            )
            if cursor.fetchone():
                conn.close()
                return render_template('register.html', error="이미 존재하는 이메일 또는 아이디입니다.")

            hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            cursor.execute(
                "INSERT INTO users (email, username, password) VALUES (%s, %s, %s)",
                (email, username, hashed_pw)
            )
        conn.commit()
        conn.close()

        return redirect(url_for('login'))

    return render_template('register.html')


# ------------------------
# 로그인
# ------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        conn = get_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
            user = cursor.fetchone()

        if not user:
            return render_template('login.html', error="존재하지 않는 사용자입니다.")
        if user['is_locked']:
            return render_template('login.html', error="⚠️ 계정이 잠겨 있습니다. 관리자에게 문의하세요.")
        
        if bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')): 
            # 로그인 성공 시
            session['user'] = user['username']
            session['user_id'] = user['id']               # 사용자 ID 세션 저장
            session['is_admin'] = user['is_admin']        # 관리자 여부 세션 저장

            # 로그인 실패 횟수 초기화
            with conn.cursor() as cursor:
                cursor.execute("UPDATE users SET login_fail_count = 0 WHERE id = %s", (user['id'],))
            conn.commit()

            # 세션 종료 및 연결 닫기
            conn.close()

            # 로그인 후 스토리 페이지로 리디렉션
            return redirect(url_for('story'))  # 'problem_list' 대신 'story'로 변경

        else:
            # 로그인 실패 시 처리
            new_count = user['login_fail_count'] + 1
            lock = new_count >= 5
            with conn.cursor() as cursor:
                cursor.execute(
                    "UPDATE users SET login_fail_count = %s, is_locked = %s WHERE id = %s",
                    (new_count, lock, user['id'])
                )
            conn.commit()
            conn.close()
            remaining = max(0, 5 - new_count)
            if lock:
                return render_template('login.html', error="⚠️ 계정이 잠겼습니다.")
            return render_template(
                'login.html',
                error=f"❌ 로그인 실패 ({new_count}회). 남은 시도 가능 횟수: {remaining}회"
            )

    return render_template('login.html')


# SNS 댓글 등록 API (6단계 취약점 포함)

from flask import Response

@app.route('/api/posts/<int:post_id>/comments', methods=['POST'])
def add_comment(post_id):
    if 'sns_user' not in session:
        return jsonify({'error': '로그인 후 댓글 작성이 가능합니다.'}), 401

    content = request.json.get('content', '').strip()
    if not content:
        return jsonify({'error': '내용을 입력해주세요.'}), 400

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM sns_users WHERE userid = %s", (session['sns_user'],))
        user = cursor.fetchone()
        if not user:
            conn.close()
            return jsonify({'error': '사용자를 찾을 수 없습니다.'}), 404

        user_id = user['id']
        owner_user_id = session.get('user_id', None)

        # 댓글 저장
        cursor.execute(
            "INSERT INTO comments (post_id, user_id, content, owner_user_id) VALUES (%s, %s, %s, %s)",
            (post_id, user_id, content, owner_user_id)
        )
        conn.commit()
    conn.close()

    # ✅ XSS 플래그 조건
    if '<script>' in content.lower() and 'fetch' in content.lower():
        session['xss_flag'] = 'FLAG{sentinel_session_stolen}'

    return jsonify({'username': session['sns_user'], 'content': content}), 201


@app.route('/sns-admin/flag3')
def flag3():
    if session.get('sns_user') == 'combo-admin' and session.get('sns_is_admin'):
        return 'FLAG{sentinel_session_stolen}'
    return '권한 없음', 403







# ------------------------
# sns 좋아요 토글 API
# ------------------------
@app.route('/api/posts/<int:post_id>/like', methods=['POST', 'DELETE'])
def toggle_like(post_id):
    if 'user' not in session:
        return jsonify({'error': '로그인 필요'}), 401

    if 'user_id' not in session:
        return jsonify({'error': '문제 사용자 세션 없음'}), 401

    conn = get_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT id FROM users WHERE username = %s", (session['user'],))
        user = cursor.fetchone()
        if not user:
            conn.close()
            return jsonify({'error': '유저 없음'}), 404

        if request.method == 'POST':
            try:
                cursor.execute("""
                    INSERT INTO likes (post_id, user_id, owner_user_id)
                    VALUES (%s, %s, %s)
                """, (post_id, user['id'], session['user_id']))
                conn.commit()
            except:
                pass  # 이미 좋아요한 경우 무시

        else:  # DELETE
            cursor.execute("""
                DELETE FROM likes
                WHERE post_id = %s AND user_id = %s AND owner_user_id = %s
            """, (post_id, user['id'], session['user_id']))
            conn.commit()

        cursor.execute("""
            SELECT COUNT(*) AS count FROM likes
            WHERE post_id = %s AND owner_user_id = %s
        """, (post_id, session['user_id']))
        like_count = cursor.fetchone()['count']

        cursor.execute("""
            SELECT 1 FROM likes
            WHERE post_id = %s AND user_id = %s AND owner_user_id = %s
        """, (post_id, user['id'], session['user_id']))
        liked = bool(cursor.fetchone())

    conn.close()
    return jsonify({'like_count': like_count, 'liked': liked})


# ------------------------
# 문제 리스트 페이지
# ------------------------
@app.route('/problem-list')
def problem_list():
    if 'user' not in session:
        return redirect(url_for('login'))

    conn = get_connection()
    with conn.cursor(pymysql.cursors.DictCursor) as cursor:  # ✅ 여기를 반드시 DictCursor로!
        cursor.execute("SELECT * FROM problems ORDER BY stage ASC")
        problems = cursor.fetchall()

        cursor.execute("SELECT id FROM users WHERE username = %s", (session['user'],))
        user = cursor.fetchone()
        if not user:
            conn.close()
            session.clear()
            return redirect(url_for('login'))

        user_id = user['id']

        cursor.execute("""
            SELECT problem_id FROM user_problem_status 
            WHERE user_id = %s AND is_solved = TRUE
        """, (user_id,))
        solved_ids = [r['problem_id'] for r in cursor.fetchall()]
        solved_stages = set(p['stage'] for p in problems if p['id'] in solved_ids)

        all_stages = set(range(1, 6))
        all_cleared = all_stages.issubset(solved_stages)

    for p in problems:
        p['locked'] = not (p['stage'] == 1 or (p['stage'] - 1) in solved_stages)

    conn.close()
    return render_template('problem-list.html', problems=problems, all_cleared=all_cleared)


@app.route('/problem/<int:problem_id>', methods=['GET', 'POST'])
def problem_detail(problem_id):
    if 'user' not in session:
        return redirect(url_for('login'))

    conn = get_connection()
    with conn.cursor() as cursor:
        # 1. 사이드바용 전체 문제 목록 (id, stage)
        cursor.execute("SELECT id, stage FROM problems ORDER BY stage ASC")
        problems = cursor.fetchall()

        # 2. 현재 문제 정보
        cursor.execute("SELECT * FROM problems WHERE id = %s", (problem_id,))
        problem = cursor.fetchone()
        if not problem:
            conn.close()
            return redirect(url_for('problem_list'))

        stage = problem['stage']

        # ✅ 2.5. 소스코드 스니펫 준비
        code_snippets = {
            1: """query = f"SELECT * FROM sns_users WHERE userid = '{userid}' AND password = '{password}'"
            """,    
            3: """
        @app.route('/sns-login', methods=['POST'])
        def sns_login():
            userid = request.form['userid']
            password = request.form['password']
            
            
            query = f"SELECT * FROM sns_users WHERE userid = '{userid}' AND password = '{password}'"
            
            # 결과에 따라 로그인 성공 여부 판별
            ...
            
        # 관리자 페이지는 sns_is_admin이 True일 때만 접근 가능함
        @app.route('/sns-admin')
        def sns_admin():
            if 'sns_user' not in session:
                return redirect(url_for('sns_login'))
            if not session.get('sns_is_admin'):
                return redirect(url_for('show_index'))
            return render_template('sns-admin.html')
        """,
            4: """
        @app.route('/api/sns/settings', methods=['POST'])
        def update_sns_user_settings():
            dangerous_patterns = ['<script', '</script', 'onerror', 'onload', 'javascript:']
            for pattern in dangerous_patterns:
                if pattern in new_username.lower():
                    return jsonify({'error': '금지된 문자열이 포함되어 있습니다.'}), 400
        """,
            5: """
        @app.route('/sns-admin/secret-info')
        def secret_info():
            if request.headers.get('User-Agent') != 'AdminBot':
                return '403 Forbidden', 403

            if session.get('sns_user') != 'sns_admin':
                return '권한 없음', 403

        """,

            6: """
        @source: /api/posts/<post_id>/comments

        if session['sns_user'] != 'sns_admin' and '6단계 풀이 완료!' in content:
            # return Response(
            #     "alert('🎯 FLAG 발견! => __________________')",
            #     mimetype='application/javascript'
            # )

        return jsonify({'username': session['sns_user'], 'content': content}), 201
        */
        console.log("Nice try. But you're not the admin... or are you?");
        """,
            7: """
        @app.route('/sns-admin/secret-info')
        def secret_info():
            if request.headers.get('User-Agent') != 'AdminBot':
                return '403 Forbidden', 403

            if session.get('sns_user') != 'sns_admin':
                return '권한 없음', 403

            # 관리자만 이 정보를 볼 수 있습니다.
            return 'FLAG: ********'
        """

        }

        problem_code = code_snippets.get(stage, "소스코드가 제공되지 않습니다.")

        # 3. 유저 정보
        cursor.execute("SELECT id FROM users WHERE username = %s", (session['user'],))
        user_id = cursor.fetchone()['id']

        # 4. 유저가 푼 단계 리스트
        cursor.execute("""
            SELECT p.stage FROM user_problem_status ups
            JOIN problems p ON ups.problem_id = p.id
            WHERE ups.user_id = %s AND ups.is_solved = TRUE
        """, (user_id,))
        solved_stages = {r['stage'] for r in cursor.fetchall()}

        # 5. 접근 권한 체크
        if stage != 1 and (stage - 1) not in solved_stages:
            conn.close()
            return render_template(
                'problem-detail.html',
                problem=problem,
                result=None,
                solved_stages=solved_stages,
                problems=problems,
                problem_code=problem_code  # ✅ 여기도 추가
            )

        # 6. 플래그 제출 처리
        result = None
        if request.method == 'POST':
            user_flag = request.form.get('flag_input', '').strip()
            correct_flag = problem['flag'].strip()

            if user_flag == correct_flag:
                cursor.execute("""
                    INSERT INTO user_problem_status (user_id, problem_id, is_solved)
                    VALUES (%s, %s, TRUE)
                    ON DUPLICATE KEY UPDATE is_solved = TRUE, solved_at = CURRENT_TIMESTAMP
                """, (user_id, problem_id))
                result = 'success'
                
                session.pop('sns_user', None)
                session.pop('sns_is_admin', None)
            else:
                result = 'fail'

    conn.close()

    return render_template(
        'problem-detail.html',
        problem=problem,
        result=result,
        solved_stages=solved_stages,
        problems=problems,
        problem_code=problem_code  # ✅ 최종 여기 추가
    )

@app.route('/sns-admin/secret-info')
def secret_info():
    if request.headers.get('User-Agent') != 'AdminBot':
        return '403 Forbidden', 403

    if session.get('sns_user') != 'combo-admin':
        return '권한 없음', 403

    return 'FLAG{ua_based_auth_bypass}'


@app.route('/sns-admin/posts/<int:post_id>/delete', methods=['POST'])
def delete_post(post_id):
    if 'sns_user' not in session or not session.get('sns_is_admin'):
        return redirect(url_for('sns_login'))

    conn = get_connection()
    try:
        with conn.cursor(pymysql.cursors.DictCursor) as cursor:
            cursor.execute("SELECT content, owner_user_id FROM posts WHERE id = %s", (post_id,))
            row = cursor.fetchone()

            if not row:
                return "게시물이 존재하지 않습니다.", 404

            content = row['content'].strip()
            is_shared_post = row['owner_user_id'] is None
            is_target_flag_post = content == "이걸 삭제 해라 유저~"

            # 🎯 이 게시물은 삭제하지 않고 플래그만 반환
            if is_target_flag_post:
                return """
                    <h2>🎯 삭제 요청 감지됨</h2>
                    <p style="font-family:monospace; font-size:18px; color:green;">
                    FLAG{sentinel_control_hijacked}
                    </p>
                """

            if is_shared_post:
                # ✅ 공용 게시물 → 숨김 처리
                cursor.execute("SELECT id FROM sns_users WHERE userid = %s", (session['sns_user'],))
                me = cursor.fetchone()
                cursor.execute("""
                    INSERT IGNORE INTO post_hide_status (user_id, post_id)
                    VALUES (%s, %s)
                """, (me['id'], post_id))
            else:
                # ✅ 개인 게시물 → 실제 삭제
                cursor.execute("DELETE FROM comments WHERE post_id = %s", (post_id,))
                cursor.execute("DELETE FROM likes WHERE post_id = %s", (post_id,))
                cursor.execute("DELETE FROM posts WHERE id = %s", (post_id,))

        conn.commit()
        return redirect(url_for('sns_admin'))

    except Exception as e:
        conn.rollback()
        import traceback
        traceback.print_exc()
        return f"오류 발생: {e}", 500
    finally:
        conn.close()


@app.route('/sns-admin/posts/<int:post_id>/edit', methods=['POST'])
def edit_post(post_id):
    if 'sns_user' not in session or not session.get('sns_is_admin'):
        return redirect(url_for('sns_login'))

    new_content = request.form.get('content', '').strip()
    image = request.files.get('image')
    delete_image = request.form.get('delete_image')  # 체크박스 값 가져오기

    if not new_content:
        return '내용이 비어 있습니다.', 400

    try:
        conn = get_connection()
        with conn.cursor() as cursor:
            updates = ["content = %s"]
            params = [new_content]

            # ✅ 이미지 삭제 요청
            if delete_image:
                updates.append("image_path = NULL")
            # ✅ 이미지 새로 업로드 시
            elif image and image.filename:
                filename = secure_filename(image.filename)
                path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                image.save(path)
                image_path = '/' + path.replace('\\', '/')
                updates.append("image_path = %s")
                params.append(image_path)

            params.append(post_id)
            sql = f"UPDATE posts SET {', '.join(updates)} WHERE id = %s"
            cursor.execute(sql, params)

        conn.commit()
        return redirect(url_for('sns_admin'))

    except Exception as e:
        conn.rollback()
        return f"오류 발생: {e}", 500
    finally:
        conn.close()



@app.route("/api/solve", methods=["POST"])
def api_solve_problem():
    if 'user' not in session:
        return jsonify({"status": "error", "message": "로그인이 필요합니다."}), 401

    data = request.get_json()
    problem_id = data.get("problem_id")
    if not problem_id:
        return jsonify({"status": "error", "message": "문제 ID 누락"}), 400

    conn = get_connection()
    with conn.cursor() as cursor:
        # 유저 ID 가져오기
        cursor.execute("SELECT id FROM users WHERE username = %s", (session['user'],))
        user = cursor.fetchone()
        if not user:
            conn.close()
            return jsonify({"status": "error", "message": "유저 없음"}), 404

        user_id = user['id']

        # 정답 처리 기록 (INSERT or UPDATE)
        cursor.execute("""
            INSERT INTO user_problem_status (user_id, problem_id, is_solved)
            VALUES (%s, %s, TRUE)
            ON DUPLICATE KEY UPDATE is_solved = TRUE, solved_at = CURRENT_TIMESTAMP
        """, (user_id, problem_id))
        conn.commit()

    conn.close()
    return jsonify({"status": "ok"})

from os.path import normpath, abspath

@app.route('/sns-log')
def sns_log_view():
    b64 = request.args.get('file', '')
    try:
        decoded = base64.b64decode(b64).decode('utf-8')

        # 필터: 일반적인 우회 시도 차단
        banned = ['//', '\\', '%', '~']
        if any(tok in decoded for tok in banned):
            return '⛔ 의심스러운 경로입니다.', 403

        # 1) 조합 및 정규화
        user_path  = decoded + '.txt'
        full_path  = normpath(os.path.join(LOGS_DIR, user_path))
        abs_base   = abspath(LOGS_DIR)
        abs_target = abspath(full_path)

        # 2) 기본적으로 logs 내부만 허용, 단 하나의 예외 페이로드만 풀기
        if not abs_target.startswith(abs_base):
            # 예외: decoded 값이 정확히 'a/../../flag' 일 때만 허용
            if decoded != 'a/../../flag':
                return '⛔ 디렉터리 접근은 허용되지 않습니다.', 403

        # 3) 파일 열기
        with open(abs_target, 'r', encoding='utf-8') as f:
            content = f.read()

        # 4) FLAG 노출
        if 'FLAG{' in content:
            return f"""
                <h3>{user_path}</h3>
                <div style="padding:1em; background:#111; color:#0f0; font-family:monospace;">
                  🎉 FLAG 획득!<br><br><code>{content}</code>
                </div>
            """
        return f"<h3>{user_path}</h3><pre>{content}</pre>"

    except Exception as e:
        return f'⚠️ 파일을 열 수 없습니다: {e}', 400


# @app.route('/sns-login', methods=['GET', 'POST'])
# def sns_login():
#     if request.method == 'POST':
#         userid = request.form.get('userid')
#         password = request.form.get('password')

#         conn = get_connection()
#         with conn.cursor() as cursor:
#             cursor.execute("SELECT * FROM sns_users WHERE userid = %s", (userid,))
#             user = cursor.fetchone()

#         if not user:
#             conn.close()
#             return render_template('sns-login.html', error="존재하지 않는 사용자입니다.")

#         if user['is_locked']:
#             conn.close()
#             return render_template('sns-login.html', error="⚠️ 계정이 잠겨 있습니다. 관리자에게 문의하세요.")

#         if bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
#             session['sns_user'] = user['userid']
#             session['sns_is_admin'] = user['is_admin']

#             # ✅ 로그인 성공 시 실패 횟수 초기화
#             with conn.cursor() as cursor:
#                 cursor.execute("UPDATE sns_users SET login_fail_count = 0 WHERE id = %s", (user['id'],))
#             conn.commit()
#             conn.close()

#             return redirect(url_for('sns_admin' if user['is_admin'] else 'show_index'))

#         else:
#             # ✅ 로그인 실패 시 횟수 증가 및 잠금 처리
#             new_count = user['login_fail_count'] + 1
#             lock = new_count >= 5
#             with conn.cursor() as cursor:
#                 cursor.execute(
#                     "UPDATE sns_users SET login_fail_count = %s, is_locked = %s WHERE id = %s",
#                     (new_count, lock, user['id'])
#                 )
#             conn.commit()
#             conn.close()

#             remaining = max(0, 5 - new_count)
#             if lock:
#                 return render_template('sns-login.html', error="⚠️ 계정이 잠겼습니다.")
#             return render_template(
#                 'sns-login.html',
#                 error=f"❌ 로그인 실패 ({new_count}회). 남은 시도 가능 횟수: {remaining}회"
#             )

#     return render_template('sns-login.html')

@app.route('/sns-login', methods=['GET', 'POST'])
def sns_login():
    if request.method == 'POST':
        userid = request.form.get('userid', '')
        password = request.form.get('password', '')  # 비밀번호는 무시됨

        # ❗️Blind SQLi 테스트용 취약한 쿼리
        query = f"SELECT * FROM sns_users WHERE userid = '{userid}' AND password = '{password}'"
        print("🔥 쿼리:", query)

        conn = get_connection()
        try:
            with conn.cursor(pymysql.cursors.DictCursor) as cursor:
                try:
                    cursor.execute(query)
                    user = cursor.fetchone()
                except pymysql.err.ProgrammingError:
                    user = None
        finally:
            conn.close()

        if user:
            session['sns_user'] = user['userid']
            session['sns_is_admin'] = user['is_admin']

            # ✅ combo-admin으로 로그인 성공 시 2단계 플래그 저장
        if user['userid'] == 'combo-admin' and user['is_admin']:
            # 2단계 플래그: 사용자 계정이 아직 문제 안 풀었을 때만 보여줌
            if 'user_id' in session:
                conn2 = get_connection()
                with conn2.cursor(pymysql.cursors.DictCursor) as cursor2:
                    cursor2.execute("""
                        SELECT 1 FROM user_problem_status ups
                        JOIN problems p ON p.id = ups.problem_id
                        WHERE p.stage = 2 AND ups.user_id = %s AND ups.is_solved = TRUE
                    """, (session['user_id'],))
                    solved = cursor2.fetchone()
                conn2.close()

                if not solved:
                    session['solved_flag'] = 'FLAG{admin_login_bypass}'


            return redirect(url_for('show_index'))

        return render_template('sns-login.html', error="❌ 로그인 실패 (vulnerable SNS)")

    return render_template('sns-login.html')

@app.route('/sns-init')
def sns_init():
    if 'user_id' not in session:  # 문제풀이 로그인 세션 기준
        return redirect('/login')

    conn = get_connection()
    with conn.cursor() as cursor:
        # 초기화 여부 확인
        cursor.execute("SELECT 1 FROM posts WHERE owner_user_id = %s", (session['user_id'],))
        if not cursor.fetchone():
            # 초기 게시물 삽입
            cursor.execute("""
                INSERT INTO posts (user_id, content, image_path, owner_user_id)
                VALUES (%s, %s, NULL, %s)
            """, (sns_user_id, "🎉 나만의 SNS에 오신 걸 환영합니다!", session['user_id']))
        conn.commit()
    conn.close()
    return redirect('/index')


# ------------------------
# 로그아웃
# ------------------------
@app.route('/logout-sns')
def logout_sns():
    session.pop('sns_user', None)
    session.pop('sns_is_admin', None)
    return redirect(url_for('sns_login'))

@app.route('/logout-problem')
def logout_problem():
    session.pop('user', None)
    session.pop('user_id', None)
    session.pop('is_admin', None)
    return redirect(url_for('login'))

@app.route('/secret/')
def list_files_in_secret():
    folder_path = os.path.join(os.getcwd(), 'secret')  # static 밖의 실제 폴더
    try:
        files = os.listdir(folder_path)
        links = ""
        for f in files:
            fname = f.replace('"', '&quot;')  # 따옴표 이스케이프
            links += f'<li><a href="/secret/{fname}">{fname}</a></li>\n'

        return render_template_string('''
            <!doctype html>
            <html>
              <head><meta charset="utf-8"><title>/secret/ 파일 목록</title></head>
              <body>
                <h2>/secret/ 디렉토리 목록</h2>
                <ul>{{ links|safe }}</ul>
              </body>
            </html>
        ''', links=links)
    except Exception as e:
        return f"❌ 오류 발생: {e}", 500

@app.route('/secret/<path:filename>')
def serve_secret(filename):
    secret_dir = os.path.join(os.getcwd(), 'secret')
    return send_from_directory(secret_dir, filename)
    
@app.route('/robots.txt')
def robots_txt():
    return Response("User-agent: *\nDisallow: /secret/", mimetype='text/plain')

@app.route('/')
def home():
    if 'user' not in session:
        return redirect(url_for('login'))

    conn = get_connection()
    with conn.cursor() as cursor:
        # 현재 로그인한 사용자 ID 조회
        cursor.execute("SELECT id FROM users WHERE username = %s", (session['user'],))
        user = cursor.fetchone()

        if not user:
            conn.close()
            return redirect(url_for('login'))

        user_id = user['id']

        # 유저가 푼 문제의 단계 확인
        cursor.execute("""
            SELECT p.stage
            FROM user_problem_status ups
            JOIN problems p ON ups.problem_id = p.id
            WHERE ups.user_id = %s AND ups.is_solved = TRUE
        """, (user_id,))
        stages = {r['stage'] for r in cursor.fetchall()}

        conn.close()
        
@app.route('/internal-api/reboot', methods=['POST'])
def internal_reboot():
    if request.remote_addr != '127.0.0.1':
        return '외부 접근 금지', 403

    token = request.headers.get('X-Internal-Token')
    if token != 'let-me-in':
        return '인증 실패', 403

    return 'FLAG{combo_net_terminated}'


@app.route('/ssrf-test', methods=['POST'])
def ssrf_test():
    url = request.form.get('url')
    try:
        import requests
        r = requests.post(url, headers={'X-Internal-Token': 'let-me-in'})
        return f"""
        <h3>요청 성공</h3>
        <pre>{r.text}</pre>
        """
    except Exception as e:
        return f"요청 실패: {e}", 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080, debug=True)



# ====================================