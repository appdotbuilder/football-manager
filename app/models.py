from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional, List
from enum import Enum


class UserRole(str, Enum):
    ADMIN = "admin"
    VIEWER = "viewer"


class MatchStatus(str, Enum):
    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TournamentStage(str, Enum):
    GROUP = "group"
    PLAYOFF = "playoff"


class PlayoffRound(str, Enum):
    ROUND_OF_16 = "round_of_16"
    QUARTER_FINAL = "quarter_final"
    SEMI_FINAL = "semi_final"
    FINAL = "final"


# Persistent models (stored in database)
class User(SQLModel, table=True):
    __tablename__ = "users"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, max_length=50)
    email: str = Field(unique=True, max_length=255, regex=r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
    role: UserRole = Field(default=UserRole.VIEWER)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Tournament(SQLModel, table=True):
    __tablename__ = "tournaments"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=1000)
    start_date: datetime
    end_date: Optional[datetime] = None
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    groups: List["Group"] = Relationship(back_populates="tournament")
    teams: List["Team"] = Relationship(back_populates="tournament")
    matches: List["Match"] = Relationship(back_populates="tournament")


class Team(SQLModel, table=True):
    __tablename__ = "teams"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100)
    code: str = Field(max_length=10)  # Short team code (e.g., "MUN", "CHE")
    country: str = Field(max_length=100)
    logo_url: Optional[str] = Field(default=None, max_length=500)
    tournament_id: int = Field(foreign_key="tournaments.id")
    group_id: Optional[int] = Field(default=None, foreign_key="groups.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    tournament: Tournament = Relationship(back_populates="teams")
    group: Optional["Group"] = Relationship(back_populates="teams")
    home_matches: List["Match"] = Relationship(
        back_populates="home_team", sa_relationship_kwargs={"foreign_keys": "[Match.home_team_id]"}
    )
    away_matches: List["Match"] = Relationship(
        back_populates="away_team", sa_relationship_kwargs={"foreign_keys": "[Match.away_team_id]"}
    )
    standings: List["Standing"] = Relationship(back_populates="team")


class Group(SQLModel, table=True):
    __tablename__ = "groups"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=50)  # e.g., "Group A", "Group B"
    tournament_id: int = Field(foreign_key="tournaments.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    tournament: Tournament = Relationship(back_populates="groups")
    teams: List[Team] = Relationship(back_populates="group")
    matches: List["Match"] = Relationship(back_populates="group")
    standings: List["Standing"] = Relationship(back_populates="group")


class Match(SQLModel, table=True):
    __tablename__ = "matches"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    tournament_id: int = Field(foreign_key="tournaments.id")
    group_id: Optional[int] = Field(default=None, foreign_key="groups.id")
    home_team_id: int = Field(foreign_key="teams.id")
    away_team_id: int = Field(foreign_key="teams.id")

    # Match details
    scheduled_time: datetime
    actual_kickoff: Optional[datetime] = None
    status: MatchStatus = Field(default=MatchStatus.SCHEDULED)
    venue: str = Field(max_length=200)

    # Scores
    home_score: Optional[int] = Field(default=None, ge=0)
    away_score: Optional[int] = Field(default=None, ge=0)

    # Tournament stage info
    stage: TournamentStage = Field(default=TournamentStage.GROUP)
    playoff_round: Optional[PlayoffRound] = None

    # Match week/round for group stage
    match_week: Optional[int] = Field(default=None, ge=1)

    # Additional match data
    attendance: Optional[int] = Field(default=None, ge=0)
    referee: Optional[str] = Field(default=None, max_length=100)
    notes: str = Field(default="", max_length=1000)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    tournament: Tournament = Relationship(back_populates="matches")
    group: Optional[Group] = Relationship(back_populates="matches")
    home_team: Team = Relationship(
        back_populates="home_matches", sa_relationship_kwargs={"foreign_keys": "[Match.home_team_id]"}
    )
    away_team: Team = Relationship(
        back_populates="away_matches", sa_relationship_kwargs={"foreign_keys": "[Match.away_team_id]"}
    )
    goals: List["Goal"] = Relationship(back_populates="match")


class Goal(SQLModel, table=True):
    __tablename__ = "goals"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    match_id: int = Field(foreign_key="matches.id")
    team_id: int = Field(foreign_key="teams.id")

    # Goal details
    player_name: str = Field(max_length=100)
    minute: int = Field(ge=0, le=120)  # Including extra time
    is_penalty: bool = Field(default=False)
    is_own_goal: bool = Field(default=False)
    is_red_card: bool = Field(default=False)  # Goal that resulted in red card

    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    match: Match = Relationship(back_populates="goals")
    team: Team = Relationship()


class Standing(SQLModel, table=True):
    __tablename__ = "standings"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    tournament_id: int = Field(foreign_key="tournaments.id")
    group_id: Optional[int] = Field(default=None, foreign_key="groups.id")
    team_id: int = Field(foreign_key="teams.id")

    # Standing statistics
    matches_played: int = Field(default=0, ge=0)
    wins: int = Field(default=0, ge=0)
    draws: int = Field(default=0, ge=0)
    losses: int = Field(default=0, ge=0)
    goals_for: int = Field(default=0, ge=0)
    goals_against: int = Field(default=0, ge=0)
    goal_difference: int = Field(default=0)
    points: int = Field(default=0, ge=0)

    # Position in group/tournament
    position: int = Field(default=1, ge=1)
    qualified_for_playoffs: bool = Field(default=False)

    # Timestamps
    last_updated: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    tournament: Tournament = Relationship()
    group: Optional[Group] = Relationship(back_populates="standings")
    team: Team = Relationship(back_populates="standings")


# Non-persistent schemas (for validation, forms, API requests/responses)
class UserCreate(SQLModel, table=False):
    username: str = Field(max_length=50)
    email: str = Field(max_length=255)
    role: UserRole = Field(default=UserRole.VIEWER)


class UserUpdate(SQLModel, table=False):
    username: Optional[str] = Field(default=None, max_length=50)
    email: Optional[str] = Field(default=None, max_length=255)
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class TournamentCreate(SQLModel, table=False):
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=1000)
    start_date: datetime
    end_date: Optional[datetime] = None


class TournamentUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: Optional[bool] = None


class TeamCreate(SQLModel, table=False):
    name: str = Field(max_length=100)
    code: str = Field(max_length=10)
    country: str = Field(max_length=100)
    logo_url: Optional[str] = Field(default=None, max_length=500)
    tournament_id: int
    group_id: Optional[int] = None


class TeamUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=100)
    code: Optional[str] = Field(default=None, max_length=10)
    country: Optional[str] = Field(default=None, max_length=100)
    logo_url: Optional[str] = Field(default=None, max_length=500)
    group_id: Optional[int] = None


class GroupCreate(SQLModel, table=False):
    name: str = Field(max_length=50)
    tournament_id: int


class MatchCreate(SQLModel, table=False):
    tournament_id: int
    group_id: Optional[int] = None
    home_team_id: int
    away_team_id: int
    scheduled_time: datetime
    venue: str = Field(max_length=200)
    stage: TournamentStage = Field(default=TournamentStage.GROUP)
    playoff_round: Optional[PlayoffRound] = None
    match_week: Optional[int] = Field(default=None, ge=1)


class MatchUpdate(SQLModel, table=False):
    scheduled_time: Optional[datetime] = None
    actual_kickoff: Optional[datetime] = None
    status: Optional[MatchStatus] = None
    venue: Optional[str] = Field(default=None, max_length=200)
    home_score: Optional[int] = Field(default=None, ge=0)
    away_score: Optional[int] = Field(default=None, ge=0)
    attendance: Optional[int] = Field(default=None, ge=0)
    referee: Optional[str] = Field(default=None, max_length=100)
    notes: Optional[str] = Field(default=None, max_length=1000)


class GoalCreate(SQLModel, table=False):
    match_id: int
    team_id: int
    player_name: str = Field(max_length=100)
    minute: int = Field(ge=0, le=120)
    is_penalty: bool = Field(default=False)
    is_own_goal: bool = Field(default=False)
    is_red_card: bool = Field(default=False)


class MatchResult(SQLModel, table=False):
    match_id: int
    home_score: int = Field(ge=0)
    away_score: int = Field(ge=0)
    goals: List[GoalCreate] = Field(default=[])


class StandingView(SQLModel, table=False):
    team_name: str
    team_code: str
    matches_played: int
    wins: int
    draws: int
    losses: int
    goals_for: int
    goals_against: int
    goal_difference: int
    points: int
    position: int
    qualified_for_playoffs: bool


class GroupStandings(SQLModel, table=False):
    group_name: str
    standings: List[StandingView]


class TournamentOverview(SQLModel, table=False):
    tournament_name: str
    total_teams: int
    total_matches: int
    completed_matches: int
    group_standings: List[GroupStandings]
    playoff_qualified_teams: List[str]
