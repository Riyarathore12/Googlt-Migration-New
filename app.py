import os
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

from flask import Flask, render_template , request
from flask_dance.contrib.google import make_google_blueprint, google
from flask_sqlalchemy import SQLAlchemy
from oauthlib.oauth2 import TokenExpiredError

app = Flask(__name__)
app.secret_key = "riya-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///migration.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# Configure Google OAuth Blueprint
google_bp = make_google_blueprint(
    client_id=os.getenv("GOOGLE_CLIENT_ID")
client_secret=os.getenv("GOOGLE_CLIENT_SECRET")
    scope=[
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
    "https://www.googleapis.com/auth/photoslibrary.readonly"
]
)
app.register_blueprint(google_bp, url_prefix="/login")
class Migration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    primary_email = db.Column(db.String(200))
    secondary_email = db.Column(db.String(200))
    photos_moved = db.Column(db.Integer)
    status = db.Column(db.String(50))

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    email = db.Column(db.String(200), unique=True)

class SecondaryAccount(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    primary_email = db.Column(db.String(200))
    secondary_email = db.Column(db.String(200))

@app.route("/connect-account", methods=["GET", "POST"])
def connect_account():

    if request.method == "POST":

        secondary_email = request.form["secondary_email"]


        resp = google.get("/oauth2/v2/userinfo")
        user_info = resp.json()

        account = SecondaryAccount(
            primary_email=user_info["email"],
            secondary_email=secondary_email
        )

        db.session.add(account)
        db.session.commit()

        return "Secondary Account Saved Successfully"

    return render_template("connect_account.html")
# Additional App Routes
@app.route("/analyze")
def analyze():

    total_users = User.query.count()
    total_secondary = SecondaryAccount.query.count()
    total_migrations = Migration.query.count()

    return f"""
    <h1>Storage Analysis</h1>

    <p>Total Users: {total_users}</p>

    <p>Connected Secondary Accounts: {total_secondary}</p>

    <p>Total Migration Records: {total_migrations}</p>
    """
@app.route("/accounts")
def accounts():

    accounts = SecondaryAccount.query.all()

    output = "<h1>Connected Accounts</h1>"

    for account in accounts:
        output += f"""
        <p>
        Primary: {account.primary_email}<br>
        Secondary: {account.secondary_email}
        </p>
        <hr>
        """

    return output

@app.route("/photos")
def photos():

    if not google.authorized:
        return "Login First"

    return f"""
    <h2>Token Available:</h2>
    <pre>{google.token}</pre>
    """
@app.route("/userinfo")
def userinfo():

    if not google.authorized:
        return "Login First"

    resp = google.get(
        "https://www.googleapis.com/oauth2/v2/userinfo"
    )


    return resp.text

@app.route("/migration-dashboard")
def migration_dashboard():

    records = Migration.query.all()

    return render_template(
        "migration_dashboard.html",
        records=records
    )

@app.route("/migration")
def migration():

    record = Migration(
        primary_email="collage749@gmail.com",
        secondary_email="backup@gmail.com",
        photos_moved=250,
        status="Completed"
    )

    db.session.add(record)
    db.session.commit()

    return "Migration Record Created"

@app.route("/reports")
def reports():

    records = Migration.query.all()

    output = "<h1>Migration Reports</h1>"

    for record in records:
        output += f"""
        <hr>
        <p>Primary: {record.primary_email}</p>
        <p>Secondary: {record.secondary_email}</p>
        <p>Photos Moved: {record.photos_moved}</p>
        <p>Status: {record.status}</p>
        """

    return output
@app.route("/users")
def users():
    all_users = User.query.all()

    output = "<h1>Registered Users</h1>"

    for user in all_users:
        output += f"""
        <p>
            ID: {user.id}<br>
            Name: {user.name}<br>
            Email: {user.email}
        </p>
        <hr>
        """

    return output
# Main Home / Dashboard Route

@app.route("/")
def home():

    if not google.authorized:
        return """
        <a href="/login/google">
            <button>Login with Google</button>
        </a>
        """

    try:
        resp = google.get("/oauth2/v2/userinfo")

    except TokenExpiredError:
        return """
        <h2>Session Expired</h2>
        <a href="/logout">Login Again</a>
        """

    if not resp.ok:
        return f"""
        Status Code: {resp.status_code}<br>
        Response: {resp.text}
        """

    user_info = resp.json()

    existing_user = User.query.filter_by(
        email=user_info["email"]
    ).first()

    if not existing_user:
        new_user = User(
            name=user_info["name"],
            email=user_info["email"]
        )

        db.session.add(new_user)
        db.session.commit()

    return render_template(
        "dashboard.html",
        name=user_info["name"],
        email=user_info["email"],
        total_users=User.query.count(),
        total_secondary=SecondaryAccount.query.count(),
        total_migrations=Migration.query.count()
    )

@app.route("/logout")
def logout():
    from flask import session
    session.clear()
    return """
    <h2>Logged Out Successfully</h2>
    <a href="/">login Again</a>
    """


@app.route("/test")
def test():
    return f"Authorized: {google.authorized}"


@app.route("/token")
def token():
    return str(google.token)
    user_info = resp.json()

    existing_user = User.query.filter_by(
    email=user_info["email"]
).first()

    if not existing_user:
        new_user = User(
            name=user_info["name"],
            email=user_info["email"]
    )
    
        db.session.add(new_user)
        db.session.commit()
    
    return render_template(
    "dashboard.html",
    name=user_info["name"],
    email=user_info["email"],
    total_users=User.query.count(),
    total_secondary=SecondaryAccount.query.count(),
    total_migrations=Migration.query.count()
)
with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)