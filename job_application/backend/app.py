import os

from datetime import (
    datetime,
    timezone
)

from flask import (

    Flask,
    request,
    jsonify,
    send_from_directory
)

from flask_cors import CORS

from werkzeug.utils import (
    secure_filename
)

# =========================================================
# FIREBASE
# =========================================================

import firebase_admin

from firebase_admin import (

    credentials,
    firestore
)

# =========================================================
# CLOUDINARY
# =========================================================

import cloudinary
import cloudinary.uploader

# =========================================================
# CONFIG
# =========================================================

from config import (

    AUDIO_FOLDER,
    RESUME_FOLDER,
    CLOUDINARY_FOLDER,
    CLOUDINARY_CLOUD_NAME,
    CLOUDINARY_API_KEY,
    CLOUDINARY_API_SECRET
)

# =========================================================
# AUTH
# =========================================================

from routes.auth_routes import (

    auth_bp,
    token_required,
    admin_required
)

# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)

CORS(app)

# =========================================================
# FIREBASE SETUP
# =========================================================

try:

    cred = credentials.Certificate(
        "firebase-adminsdk.json"
    )

    firebase_admin.initialize_app(
        cred
    )

    db = firestore.client()

    print(
        "[OK] Firebase Connected Successfully"
    )

except Exception as e:

    print(
        "[ERROR] Firebase Error:",
        e
    )

    db = None

# =========================================================
# CLOUDINARY SETUP
# =========================================================

USE_CLOUDINARY = all([

    CLOUDINARY_CLOUD_NAME,
    CLOUDINARY_API_KEY,
    CLOUDINARY_API_SECRET
])

if USE_CLOUDINARY:

    cloudinary.config(

        cloud_name=CLOUDINARY_CLOUD_NAME,
        api_key=CLOUDINARY_API_KEY,
        api_secret=CLOUDINARY_API_SECRET
    )

    print(
        "[OK] Cloudinary Configured"
    )

else:

    print(
        "[WARN] Cloudinary Not Configured"
    )

# =========================================================
# CLOUDINARY HELPER
# =========================================================

def upload_to_cloudinary(

    file_obj,
    folder,
    public_id=None,
    resource_type="auto"
):

    if file_obj is None:

        return None

    try:

        file_obj.stream.seek(0)

        upload_params = {

            "folder": folder,
            "resource_type": resource_type,
            # "type": "upload",
            # "access_mode": "public",
            "overwrite": True
        }

        if public_id:

            upload_params["public_id"] = public_id

        result = cloudinary.uploader.upload(

            file_obj.stream,
            **upload_params
        )

        secure_url = result.get(
            "secure_url"
        )

        print(
            f"[OK] Uploaded: {secure_url}"
        )

        return secure_url

    except Exception as e:

        print(
            "CLOUDINARY ERROR:",
            e
        )

        return None

# =========================================================
# REGISTER BLUEPRINTS
# =========================================================

app.register_blueprint(auth_bp)

# =========================================================
# SAVE LOCAL FILE
# =========================================================

def save_file(

    file_obj,
    folder,
    filename_override=None
):

    if file_obj is None:

        return None

    filename = (

        filename_override or
        secure_filename(
            file_obj.filename
        )
    )

    if not filename:

        return None

    os.makedirs(

        folder,
        exist_ok=True
    )

    path = os.path.join(

        folder,
        filename
    )

    file_obj.save(path)

    return path.replace(
        "\\",
        "/"
    )

# =========================================================
# FIELD FORMAT
# =========================================================

def field(

    text_value,
    audio_path
):

    return {

        "text":
            text_value
            if text_value else "",

        "audio":
            audio_path
    }

# =========================================================
# ROOT
# =========================================================

@app.route("/")
def root():

    return jsonify({

        "status":
            "running",

        "project":
            "Job Application System",

        "database":
            "Firebase Firestore",

        "storage":
            "Cloudinary"
    })

# =========================================================
# HEALTH
# =========================================================

@app.route("/health")
def health():

    return jsonify({

        "status":
            "ok",

        "firebase":
            "connected"
    })

# =========================================================
# SUBMIT APPLICATION
# =========================================================

@app.route(
    "/submit-application",
    methods=["POST"]
)

@token_required

def submit_application():

    try:

        current_user = request.user

        # =====================================================
        # HELPER
        # =====================================================

        def get(name):

            return request.form.get(
                name,
                ""
            )

        # =====================================================
        # TEXT FIELDS
        # =====================================================

        job_code = get("job_code")

        first_name = get("first_name")
        last_name = get("last_name")
        dob = get("dob")

        tenth_mark = get("tenth_mark")
        twelfth_mark = get("twelfth_mark")

        ug_cgpa = get("ug_cgpa")

        about_yourself = get(
            "about_yourself"
        )

        comfortable_technology = get(
            "comfortable_technology"
        )

        timestamp = str(

            int(
                datetime.now(
                    timezone.utc
                ).timestamp()
            )
        )

        # =====================================================
        # AUDIO HELPER
        # =====================================================

        def audio(field_name):

            file_obj = request.files.get(
                field_name
            )

            if not file_obj:

                return None

            filename = secure_filename(

                f"{field_name}_{timestamp}.webm"
            )

            # CLOUDINARY

            if USE_CLOUDINARY:

                public_id = (

                    f"{current_user['id']}/audios/"
                    f"{filename}"
                )

                return upload_to_cloudinary(

                    file_obj,
                    f"{CLOUDINARY_FOLDER}/audios",
                    public_id=public_id,
                    resource_type="auto"
                )

            # LOCAL STORAGE

            return save_file(

                file_obj,
                AUDIO_FOLDER,
                filename
            )

        # =====================================================
        # AUDIO FILES
        # =====================================================

        first_name_audio = audio(
            "first_name_audio"
        )

        last_name_audio = audio(
            "last_name_audio"
        )

        dob_audio = audio(
            "dob_audio"
        )

        about_yourself_audio = audio(
            "about_yourself_audio"
        )

        comfortable_technology_audio = audio(
            "comfortable_technology_audio"
        )

        # =====================================================
        # RESUME
        # =====================================================

        resume_file = request.files.get(
            "resume"
        )

        resume_path = None

        if (

            resume_file and
            resume_file.filename

        ):

            filename = (

                f"{current_user['id']}_"
                f"{timestamp}_"
                f"{secure_filename(resume_file.filename)}"
            )

            # CLOUDINARY

            if USE_CLOUDINARY:

                public_id = (

                    f"{current_user['id']}/resumes/"
                    f"{os.path.splitext(filename)[0]}"
                )

                resume_path = upload_to_cloudinary(
                resume_file,
                f"{CLOUDINARY_FOLDER}/resumes",
                public_id=(
                    f"{current_user['id']}/resumes/"
                    f"{timestamp}_"
                    f"{os.path.splitext(filename)[0]}"
                ),
                resource_type="raw"
)

            # LOCAL STORAGE

            else:

                resume_path = save_file(

                    resume_file,
                    RESUME_FOLDER,
                    filename
                )

        # =====================================================
        # DATE
        # =====================================================

        now_time = (

            datetime.now(
                timezone.utc
            ).isoformat()
        )

        # =====================================================
        # DOCUMENT
        # =====================================================

        document = {

            "user_id":
                current_user["id"],

            "user_email":
                current_user["email"],

            "group":
                current_user["group"],

            "job_code":
                job_code,

            "first_name":
                field(
                    first_name,
                    first_name_audio
                ),

            "last_name":
                field(
                    last_name,
                    last_name_audio
                ),

            "dob":
                field(
                    dob,
                    dob_audio
                ),

            "tenth_mark":
                tenth_mark,

            "twelfth_mark":
                twelfth_mark,

            "ug_cgpa":
                ug_cgpa,

            "about_yourself":
                field(
                    about_yourself,
                    about_yourself_audio
                ),

            "comfortable_technology":
                field(
                    comfortable_technology,
                    comfortable_technology_audio
                ),

            "resume_path":
                resume_path,

            "created_at":
                now_time,

            "updated_at":
                now_time
        }

        db.collection(
            "applications"
        ).add(document)

        return jsonify({

            "success": True,

            "message":
                "Application Submitted Successfully"
        })

    except Exception as e:

        print(
            "SUBMIT ERROR:",
            e
        )

        return jsonify({

            "success": False,

            "message":
                str(e)
        }), 500

# =========================================================
# GET APPLICATIONS
# =========================================================

@app.route(
    "/applications",
    methods=["GET"]
)

@token_required
@admin_required

def get_applications():

    try:

        docs = db.collection(
            "applications"
        ).stream()

        applications = []

        for doc in docs:

            data = doc.to_dict()

            data["id"] = doc.id

            applications.append(data)

        return jsonify({

            "success": True,

            "count":
                len(applications),

            "data":
                applications
        })

    except Exception as e:

        return jsonify({

            "success": False,

            "message":
                str(e)
        }), 500

# =========================================================
# GET USERS
# =========================================================

@app.route(
    "/users",
    methods=["GET"]
)

@token_required
@admin_required

def get_users():

    try:

        docs = db.collection(
            "users"
        ).stream()

        users = []

        for doc in docs:

            data = doc.to_dict()

            data["id"] = doc.id

            data.pop(
                "password",
                None
            )

            users.append(data)

        return jsonify({

            "success": True,

            "data":
                users
        })

    except Exception as e:

        return jsonify({

            "success": False,

            "message":
                str(e)
        }), 500

# =========================================================
# LOCAL AUDIO
# =========================================================

@app.route(
    "/audio/<filename>"
)

@token_required

def get_audio(filename):

    return send_from_directory(

        AUDIO_FOLDER,
        filename
    )

# =========================================================
# LOCAL RESUME
# =========================================================

@app.route(
    "/resume/<filename>"
)

@token_required
@admin_required

def get_resume(filename):

    return send_from_directory(

        RESUME_FOLDER,
        filename
    )

# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":

    print(
        "[START] Flask Server Running"
    )

    print(
        "http://127.0.0.1:5000"
    )

    app.run(

        debug=True,
        host="0.0.0.0",
        port=5000
    )