import os
from datetime import datetime

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    url_for,
    abort
)

from flask_login import (
    UserMixin,
    login_user,
    LoginManager,
    login_required,
    current_user,
    logout_user
)

from flask_bootstrap import Bootstrap5
from flask_sqlalchemy import SQLAlchemy

from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship
)

from sqlalchemy import (
    Integer,
    String,
    DateTime,
    ForeignKey
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from flask_socketio import (
    SocketIO,
    join_room,
    leave_room,
    emit
)

from form_chats import (
    RegisterForm,
    LoginForm
)


# =========================================================
# DATABASE
# =========================================================

class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)


# =========================================================
# APP
# =========================================================

app = Flask(__name__)


app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "development-secret-change-this"
)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///chat.db"

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


# =========================================================
# SECURITY SETTINGS
# =========================================================

app.config["SESSION_COOKIE_HTTPONLY"] = True

app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Change to True when using HTTPS in production
app.config["SESSION_COOKIE_SECURE"] = False


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

db.init_app(app)


# =========================================================
# BOOTSTRAP
# =========================================================

bootstrap = Bootstrap5(app)


# =========================================================
# LOGIN MANAGER
# =========================================================

login_manager = LoginManager()

login_manager.login_view = "login"

login_manager.login_message = "Please login first."

login_manager.login_message_category = "warning"

login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):

    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return None

    return db.session.get(User, user_id)


# =========================================================
# SOCKET.IO
# =========================================================

socketio = SocketIO(
    app,
    cors_allowed_origins="*"
)


# =========================================================
# MODELS
# =========================================================

class User(UserMixin, db.Model):

    __tablename__ = "user"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(250),
        nullable=False,
        unique=True,
        index=True
    )

    password: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    # -----------------------------------------------------
    # Relationships
    # -----------------------------------------------------

    conversation_members = relationship(
        "ConversationMember",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    sent_messages = relationship(
        "Message",
        back_populates="sender"
    )


class ConversationMember(db.Model):

    __tablename__ = "member"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversation.id"),
        nullable=False
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("user.id"),
        nullable=False
    )

    # -----------------------------------------------------
    # Relationships
    # -----------------------------------------------------

    user = relationship(
        "User",
        back_populates="conversation_members"
    )

    conversation = relationship(
        "Conversation",
        back_populates="conversation_members"
    )


class Conversation(db.Model):

    __tablename__ = "conversation"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    # -----------------------------------------------------
    # Relationships
    # -----------------------------------------------------

    conversation_members = relationship(
        "ConversationMember",
        back_populates="conversation",
        cascade="all, delete-orphan"
    )

    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at"
    )


class Message(db.Model):

    __tablename__ = "message"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    content: Mapped[str] = mapped_column(
        String(2000),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversation.id"),
        nullable=False
    )

    sender_id: Mapped[int] = mapped_column(
        ForeignKey("user.id"),
        nullable=False
    )

    # -----------------------------------------------------
    # Relationships
    # -----------------------------------------------------

    conversation = relationship(
        "Conversation",
        back_populates="messages"
    )

    sender = relationship(
        "User",
        back_populates="sent_messages"
    )


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

with app.app_context():

    db.create_all()


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def user_is_member(conversation, user_id):

    return any(
        member.user_id == user_id
        for member in conversation.conversation_members
    )


def get_other_user(conversation):

    for member in conversation.conversation_members:

        if member.user_id != current_user.id:

            return member.user

    return None


def find_existing_conversation(
    user_one_id,
    user_two_id
):

    for member in current_user.conversation_members:

        conversation = member.conversation

        member_ids = {
            m.user_id
            for m in conversation.conversation_members
        }

        if member_ids == {
            user_one_id,
            user_two_id
        }:

            return conversation

    return None


# =========================================================
# LOGIN
# =========================================================

@app.route(
    "/",
    methods=["GET", "POST"]
)
def login():

    if current_user.is_authenticated:

        return redirect(
            url_for("dashboard")
        )

    form = LoginForm()

    if form.validate_on_submit():

        email = form.email.data.strip().lower()

        user = db.session.execute(
            db.select(User).where(
                User.email == email
            )
        ).scalar_one_or_none()

        if not user:

            flash(
                "Invalid email or password.",
                "danger"
            )

            return redirect(
                url_for("login")
            )

        if not check_password_hash(
            user.password,
            form.password.data
        ):

            flash(
                "Invalid email or password.",
                "danger"
            )

            return redirect(
                url_for("login")
            )

        login_user(user)

        return redirect(
            url_for("dashboard")
        )

    return render_template(
        "login.html",
        form=form
    )


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
@login_required
def logout():

    logout_user()

    return redirect(
        url_for("login")
    )


# =========================================================
# REGISTER
# =========================================================

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if current_user.is_authenticated:

        return redirect(
            url_for("dashboard")
        )

    form = RegisterForm()

    if form.validate_on_submit():

        name = form.name.data.strip()

        email = form.email.data.strip().lower()

        existing_user = db.session.execute(
            db.select(User).where(
                User.email == email
            )
        ).scalar_one_or_none()

        if existing_user:

            flash(
                "An account with that email already exists.",
                "warning"
            )

            return redirect(
                url_for("login")
            )

        password_hash = generate_password_hash(
            form.password.data,
            method="pbkdf2:sha256",
            salt_length=16
        )

        new_user = User(
            name=name,
            email=email,
            password=password_hash
        )

        db.session.add(new_user)

        db.session.commit()

        flash(
            "Account created successfully. Please login.",
            "success"
        )

        return redirect(
            url_for("login")
        )

    return render_template(
        "register.html",
        form=form
    )


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
@login_required
def dashboard():

    conversations = []

    for member in current_user.conversation_members:

        conversation = member.conversation

        conversations.append(conversation)

    # -----------------------------------------------------
    # Sort newest conversation first
    # -----------------------------------------------------

    conversations.sort(
        key=lambda conversation: (
            conversation.messages[-1].created_at
            if conversation.messages
            else conversation.created_at
        ),
        reverse=True
    )

    return render_template(
        "dashboard.html",
        conversations=conversations
    )


# =========================================================
# USERS
# =========================================================

@app.route("/users")
@login_required
def users():

    users = db.session.execute(
        db.select(User)
        .where(
            User.id != current_user.id
        )
        .order_by(User.name)
    ).scalars().all()

    return render_template(
        "users.html",
        users=users
    )


# =========================================================
# START CHAT
# =========================================================

@app.route(
    "/start-chat/<int:user_id>",
    methods=["POST"]
)
@login_required
def start_chat(user_id):

    other_user = db.session.get(
        User,
        user_id
    )

    # -----------------------------------------------------
    # User doesn't exist
    # -----------------------------------------------------

    if not other_user:

        abort(404)

    # -----------------------------------------------------
    # Prevent messaging yourself
    # -----------------------------------------------------

    if other_user.id == current_user.id:

        flash(
            "You cannot message yourself.",
            "warning"
        )

        return redirect(
            url_for("users")
        )

    # -----------------------------------------------------
    # Check existing conversation
    # -----------------------------------------------------

    existing_conversation = find_existing_conversation(
        current_user.id,
        other_user.id
    )

    if existing_conversation:

        return redirect(
            url_for(
                "chat",
                conversation_id=existing_conversation.id
            )
        )

    # -----------------------------------------------------
    # Create conversation
    # -----------------------------------------------------

    conversation = Conversation()

    db.session.add(conversation)

    db.session.flush()

    # -----------------------------------------------------
    # Add current user
    # -----------------------------------------------------

    current_member = ConversationMember(
        conversation_id=conversation.id,
        user_id=current_user.id
    )

    # -----------------------------------------------------
    # Add other user
    # -----------------------------------------------------

    other_member = ConversationMember(
        conversation_id=conversation.id,
        user_id=other_user.id
    )

    db.session.add(current_member)

    db.session.add(other_member)

    db.session.commit()

    # -----------------------------------------------------
    # Open chat
    # -----------------------------------------------------

    return redirect(
        url_for(
            "chat",
            conversation_id=conversation.id
        )
    )


# =========================================================
# CHAT PAGE
# =========================================================

@app.route(
    "/chat/<int:conversation_id>"
)
@login_required
def chat(conversation_id):

    conversation = db.session.get(
        Conversation,
        conversation_id
    )

    if not conversation:

        abort(404)

    # -----------------------------------------------------
    # Security: make sure user belongs to conversation
    # -----------------------------------------------------

    if not user_is_member(
        conversation,
        current_user.id
    ):

        abort(403)

    other_user = get_other_user(
        conversation
    )

    return render_template(
        "chat.html",
        conversation=conversation,
        other_user=other_user
    )


# =========================================================
# SEND MESSAGE - HTTP FALLBACK
# =========================================================

@app.route(
    "/chat/<int:conversation_id>/send",
    methods=["POST"]
)
@login_required
def send_message(conversation_id):

    conversation = db.session.get(
        Conversation,
        conversation_id
    )

    if not conversation:

        abort(404)

    # -----------------------------------------------------
    # Security: verify membership
    # -----------------------------------------------------

    if not user_is_member(
        conversation,
        current_user.id
    ):

        abort(403)

    # -----------------------------------------------------
    # Get message
    # -----------------------------------------------------

    content = request.form.get(
        "content",
        ""
    ).strip()

    if not content:

        return redirect(
            url_for(
                "chat",
                conversation_id=conversation_id
            )
        )

    # -----------------------------------------------------
    # Message length protection
    # -----------------------------------------------------

    if len(content) > 2000:

        flash(
            "Message is too long.",
            "danger"
        )

        return redirect(
            url_for(
                "chat",
                conversation_id=conversation_id
            )
        )

    # -----------------------------------------------------
    # Save message
    # -----------------------------------------------------

    message = Message(
        content=content,
        conversation=conversation,
        sender=current_user
    )

    db.session.add(message)

    db.session.commit()

    return redirect(
        url_for(
            "chat",
            conversation_id=conversation_id
        )
    )


# =========================================================
# SOCKET.IO CONNECT
# =========================================================

@socketio.on("connect")
def handle_connect():

    if not current_user.is_authenticated:

        return False

    print(
        f"User {current_user.id} connected."
    )


# =========================================================
# SOCKET.IO DISCONNECT
# =========================================================

@socketio.on("disconnect")
def handle_disconnect():

    if current_user.is_authenticated:

        print(
            f"User {current_user.id} disconnected."
        )


# =========================================================
# JOIN CONVERSATION
# =========================================================

@socketio.on("join_conversation")
def handle_join_conversation(data):

    if not current_user.is_authenticated:

        return

    if not isinstance(data, dict):

        return

    conversation_id = data.get(
        "conversation_id"
    )

    if not conversation_id:

        return

    try:

        conversation_id = int(
            conversation_id
        )

    except (TypeError, ValueError):

        return

    conversation = db.session.get(
        Conversation,
        conversation_id
    )

    if not conversation:

        return

    # -----------------------------------------------------
    # Security: verify membership
    # -----------------------------------------------------

    if not user_is_member(
        conversation,
        current_user.id
    ):

        return

    room = f"conversation_{conversation_id}"

    join_room(room)

    print(
        f"User {current_user.id} joined {room}"
    )


# =========================================================
# LEAVE CONVERSATION
# =========================================================

@socketio.on("leave_conversation")
def handle_leave_conversation(data):

    if not current_user.is_authenticated:

        return

    if not isinstance(data, dict):

        return

    conversation_id = data.get(
        "conversation_id"
    )

    if not conversation_id:

        return

    try:

        conversation_id = int(
            conversation_id
        )

    except (TypeError, ValueError):

        return

    conversation = db.session.get(
        Conversation,
        conversation_id
    )

    if not conversation:

        return

    if not user_is_member(
        conversation,
        current_user.id
    ):

        return

    room = f"conversation_{conversation_id}"

    leave_room(room)

    print(
        f"User {current_user.id} left {room}"
    )


# =========================================================
# REAL-TIME SEND MESSAGE
# =========================================================

@socketio.on("send_message")
def handle_send_message(data):

    # -----------------------------------------------------
    # Authentication
    # -----------------------------------------------------

    if not current_user.is_authenticated:

        return

    # -----------------------------------------------------
    # Validate incoming data
    # -----------------------------------------------------

    if not isinstance(data, dict):

        return

    conversation_id = data.get(
        "conversation_id"
    )

    content = data.get(
        "message"
    )

    if not conversation_id:

        return

    if not content:

        return

    # -----------------------------------------------------
    # Validate conversation ID
    # -----------------------------------------------------

    try:

        conversation_id = int(
            conversation_id
        )

    except (TypeError, ValueError):

        return

    # -----------------------------------------------------
    # Clean message
    # -----------------------------------------------------

    content = str(
        content
    ).strip()

    if not content:

        return

    # -----------------------------------------------------
    # Message length protection
    # -----------------------------------------------------

    if len(content) > 2000:

        return

    # -----------------------------------------------------
    # Find conversation
    # -----------------------------------------------------

    conversation = db.session.get(
        Conversation,
        conversation_id
    )

    if not conversation:

        return

    # -----------------------------------------------------
    # Security: verify membership
    # -----------------------------------------------------

    if not user_is_member(
        conversation,
        current_user.id
    ):

        return

    # -----------------------------------------------------
    # Save message to database
    # -----------------------------------------------------

    message = Message(
        content=content,
        conversation=conversation,
        sender=current_user
    )

    db.session.add(message)

    db.session.commit()

    # -----------------------------------------------------
    # Room
    # -----------------------------------------------------

    room = f"conversation_{conversation.id}"

    # -----------------------------------------------------
    # Send message to everyone in room
    # -----------------------------------------------------

    emit(
        "receive_message",
        {
            "message": message.content,
            "sender_id": message.sender_id,
            "sender_name": current_user.name,
            "created_at": message.created_at.strftime(
                "%I:%M %p"
            )
        },
        room=room
    )


# =========================================================
# TYPING INDICATOR
# =========================================================

@socketio.on("typing")
def handle_typing(data):

    if not current_user.is_authenticated:

        return

    if not isinstance(data, dict):

        return

    conversation_id = data.get(
        "conversation_id"
    )

    if not conversation_id:

        return

    try:

        conversation_id = int(
            conversation_id
        )

    except (TypeError, ValueError):

        return

    conversation = db.session.get(
        Conversation,
        conversation_id
    )

    if not conversation:

        return

    # -----------------------------------------------------
    # Security: verify membership
    # -----------------------------------------------------

    if not user_is_member(
        conversation,
        current_user.id
    ):

        return

    room = f"conversation_{conversation_id}"

    emit(
        "user_typing",
        {
            "user_id": current_user.id,
            "typing": True
        },
        to=room,
        include_self=False
    )


# =========================================================
# STOP TYPING
# =========================================================

@socketio.on("stop_typing")
def handle_stop_typing(data):

    if not current_user.is_authenticated:

        return

    if not isinstance(data, dict):

        return

    conversation_id = data.get(
        "conversation_id"
    )

    if not conversation_id:

        return

    try:

        conversation_id = int(
            conversation_id
        )

    except (TypeError, ValueError):

        return

    conversation = db.session.get(
        Conversation,
        conversation_id
    )

    if not conversation:

        return

    if not user_is_member(
        conversation,
        current_user.id
    ):

        return

    room = f"conversation_{conversation_id}"

    emit(
        "user_typing",
        {
            "user_id": current_user.id,
            "typing": False
        },
        to=room,
        include_self=False
    )


# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    socketio.run(
        app,
        debug=True
    )