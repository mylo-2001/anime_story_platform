"""
Database Models για την Πλατφόρμα Ιστοριών Anime
"""
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

# Association tables
followers = db.Table(
    "followers",
    db.Column("follower_id", db.Integer, db.ForeignKey("user.id")),
    db.Column("followed_id", db.Integer, db.ForeignKey("user.id")),
)

user_favorites = db.Table(
    "user_favorites",
    db.Column("user_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
    db.Column("story_id", db.Integer, db.ForeignKey("story.id"), primary_key=True),
)

user_likes = db.Table(
    "user_likes",
    db.Column("user_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
    db.Column("story_id", db.Integer, db.ForeignKey("story.id"), primary_key=True),
)

story_tags = db.Table(
    "story_tags",
    db.Column("story_id", db.Integer, db.ForeignKey("story.id")),
    db.Column("tag_id", db.Integer, db.ForeignKey("tag.id")),
)

story_collaborators = db.Table(
    "story_collaborators",
    db.Column("story_id", db.Integer, db.ForeignKey("story.id"), primary_key=True),
    db.Column("user_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
)


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    stories = db.relationship("Story", backref="author", lazy=True)
    favorite_stories = db.relationship(
        "Story", secondary=user_favorites, backref="favorited_by", lazy="dynamic"
    )
    liked_stories = db.relationship(
        "Story", secondary=user_likes, backref="liked_by", lazy="dynamic"
    )
    followed = db.relationship(
        "User",
        secondary=followers,
        primaryjoin=(followers.c.follower_id == id),
        secondaryjoin=(followers.c.followed_id == id),
        backref=db.backref("followers", lazy="dynamic"),
        lazy="dynamic",
    )
    is_online = db.Column(db.Boolean, default=False)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    xp = db.Column(db.Integer, default=0)
    level = db.Column(db.Integer, default=1)
    total_hours = db.Column(db.Float, default=0.0)
    profile_picture = db.Column(db.String(200), default=None)
    bio = db.Column(db.Text, default="")
    email = db.Column(db.String(150), unique=True, default=None)
    instagram_link = db.Column(db.String(200), default=None)
    twitter_link = db.Column(db.String(200), default=None)
    website = db.Column(db.String(200), default=None)

    def is_following(self, user):
        return user in self.followed

    def follow(self, user):
        if not self.is_following(user):
            self.followed.append(user)

    def unfollow(self, user):
        if self.is_following(user):
            self.followed.remove(user)

    def has_favorited(self, story):
        return story in self.favorite_stories

    def add_favorite(self, story):
        if not self.has_favorited(story):
            self.favorite_stories.append(story)

    def remove_favorite(self, story):
        if self.has_favorited(story):
            self.favorite_stories.remove(story)

    def has_liked(self, story):
        return story in self.liked_stories

    def add_like(self, story):
        if not self.has_liked(story):
            self.liked_stories.append(story)

    def remove_like(self, story):
        if self.has_liked(story):
            self.liked_stories.remove(story)

    def update_level(self):
        self.level = 1 + (self.xp // 100)

    def check_award_badges(self):
        """Award badges based on activity milestones."""
        # Story author badge: 5+ stories
        if len(self.stories) >= 5:
            pass  # TODO: implement badge system
        # Commenter badge: 10+ comments
        comment_count = Comment.query.filter_by(user_id=self.id).count()
        if comment_count >= 10:
            pass  # TODO: implement badge system


class Universe(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    lore = db.Column(db.Text, default="")
    rules = db.Column(db.Text, default="")
    creator_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_public = db.Column(db.Boolean, default=True)
    creator = db.relationship("User", backref="universes")
    members = db.relationship(
        "UniverseMembership", backref="universe", lazy=True, cascade="all, delete-orphan"
    )
    stories = db.relationship("Story", backref="universe", lazy=True)


class UniverseMembership(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    universe_id = db.Column(db.Integer, db.ForeignKey("universe.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    role = db.Column(db.String(20), default="member")
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship("User", backref="universe_memberships")

    __table_args__ = (
        db.UniqueConstraint("universe_id", "user_id", name="unique_universe_membership"),
    )


class Story(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150))
    summary = db.Column(db.Text, default="")
    content = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    likes = db.Column(db.Integer, default=0)
    rating = db.Column(db.Float, default=0.0)
    rating_count = db.Column(db.Integer, default=0)
    is_locked = db.Column(db.Boolean, default=False)
    is_collaborative = db.Column(db.Boolean, default=False)
    story_types = db.Column(db.String(200), default="General")
    characters = db.Column(db.String(500), default="")
    universe_id = db.Column(db.Integer, db.ForeignKey("universe.id"), nullable=True)
    total_words = db.Column(db.Integer, default=0)
    total_views = db.Column(db.Integer, default=0)
    avg_reading_time = db.Column(db.Float, default=0.0)
    comments = db.relationship(
        "Comment", backref="story", lazy=True, cascade="all, delete-orphan"
    )
    poll = db.relationship(
        "Poll", backref="story", uselist=False, cascade="all, delete-orphan"
    )
    collaborators = db.relationship(
        "User",
        secondary="story_collaborators",
        backref="collaborative_stories",
        lazy="dynamic",
    )

    def get_average_rating(self):
        return self.rating

    def get_rating_count(self):
        return self.rating_count

    def update_word_count(self):
        """Recompute word count from all chapters (not story.content which is deprecated)."""
        total = sum(ch.word_count for ch in self.chapters) if self.chapters else 0
        self.total_words = total
        self.avg_reading_time = total / 200.0


class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    story_id = db.Column(db.Integer, db.ForeignKey("story.id"))
    author = db.relationship("User", backref="comments")


class Rating(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    story_id = db.Column(db.Integer, db.ForeignKey("story.id"))
    user = db.relationship("User", backref="ratings")
    story = db.relationship("Story", backref="ratings")


class ChapterRating(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    rating = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    chapter_id = db.Column(db.Integer, db.ForeignKey("story_chapter.id"))
    user = db.relationship("User", backref="chapter_ratings")
    chapter = db.relationship("StoryChapter", backref="ratings")


class Poll(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.String(300), nullable=False)
    option_a = db.Column(db.String(150), nullable=False)
    option_b = db.Column(db.String(150), nullable=False)
    votes_a = db.Column(db.Integer, default=0)
    votes_b = db.Column(db.Integer, default=0)
    story_id = db.Column(db.Integer, db.ForeignKey("story.id"), unique=True)
    voters = db.Column(db.Text, default="")


class Tag(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    category = db.Column(db.String(50))
    stories = db.relationship("Story", secondary="story_tags", backref="tags")


class StoryView(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    story_id = db.Column(db.Integer, db.ForeignKey("story.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    view_date = db.Column(db.DateTime, default=datetime.utcnow)
    time_spent = db.Column(db.Integer, default=0)
    story = db.relationship("Story", backref="views")


class StoryChapter(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    story_id = db.Column(db.Integer, db.ForeignKey("story.id"), nullable=False)
    chapter_number = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    word_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    story = db.relationship("Story", backref="chapters")

    # Bug #10: Prevent duplicate chapter numbers for the same story
    __table_args__ = (
        db.UniqueConstraint('story_id', 'chapter_number', name='unique_chapter_number'),
    )


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    type = db.Column(db.String(50), nullable=False)
    message = db.Column(db.Text, nullable=False)
    read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    related_story_id = db.Column(db.Integer, db.ForeignKey("story.id"), nullable=True)
    related_universe_id = db.Column(db.Integer, nullable=True)
    requester_user_id = db.Column(db.Integer, nullable=True)
    user = db.relationship("User", backref="notifications")

    @property
    def resolved_universe_id(self):
        if self.related_universe_id is not None:
            return self.related_universe_id
        if self.type in {"universe_join_request", "universe_join_response"}:
            return self.related_story_id
        return None

    @property
    def resolved_requester_user_id(self):
        return self.requester_user_id
