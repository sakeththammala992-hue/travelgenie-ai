from pydantic import BaseModel, Field
from typing import List, Optional, Any

class RegisterIn(BaseModel):
    name: str; email: str; password: str
class LoginIn(BaseModel):
    email: str; password: str

class TripRequest(BaseModel):
    origin: str = "Delhi"
    destination_id: Optional[str] = None
    destination_type: Optional[str] = None
    start_date: Optional[str] = None  # YYYY-MM-DD
    days: int = Field(default=3, ge=1, le=30)
    travellers: int = Field(default=2, ge=1, le=50)
    budget: int = Field(default=60000, ge=1000)
    preferred_transport: Optional[str] = None  # Flight/Train/Bus/Car
    hotel_category: Optional[str] = "mid"
    traveller_type: Optional[str] = "family"
    interests: List[str] = []
    food_preference: Optional[str] = None
    title: Optional[str] = None

class KBQuery(BaseModel):
    question: str
class BayesianIn(BaseModel):
    evidence: dict
class SearchIn(BaseModel):
    destination_id: str = "jaipur"
class FeedbackIn(BaseModel):
    trip_id: str; rating: int = Field(ge=1,le=5); comment: str = ""
class ChatIn(BaseModel):
    message: str
class ItineraryEdit(BaseModel):
    day: int; action: str; attraction_name: str  # add/remove/move

# --- Premium v2 models ---
class NLPlanIn(BaseModel):
    text: str
    answers: Optional[dict] = None
    user_id: Optional[str] = None
class CompanionIn(BaseModel):
    message: str
    trip_id: Optional[str] = None
class BudgetAdjustIn(BaseModel):
    trip_id: str
    target_budget: int
class ReplanIn(BaseModel):
    changes: dict
class GroupIn(BaseModel):
    name: str; owner_id: Optional[str] = None; trip_id: Optional[str] = None
class MemberIn(BaseModel):
    name: str; email: Optional[str] = None
class PreferenceIn(BaseModel):
    member_id: str; interests: List[str] = []; budget_share_inr: Optional[int] = None; note: str = ""
class VoteIn(BaseModel):
    member_id: str; item_type: str; item_id: str; vote: int = 1
class GroupExpenseIn(BaseModel):
    title: str; amount_inr: int; paid_by: str; split_among: List[str] = []
class ExpenseIn(BaseModel):
    trip_id: Optional[str] = None; category: str; amount_inr: int; note: str = ""; date: Optional[str] = None
class ReviewIn(BaseModel):
    destination_id: str; rating: int = Field(ge=1, le=5); hotel_name: Optional[str] = None
    activity_ratings: Optional[dict] = None; comment: str = ""; expense_accuracy: Optional[str] = None
    user_id: Optional[str] = None
class MemoryIn(BaseModel):
    user_id: str; preferences: dict
class DocAskIn(BaseModel):
    question: str

# --- v3 models ---
class SimulateIn(BaseModel):
    trip_id: str; changes: dict
class ComparePlansIn(BaseModel):
    origin: str = "Delhi"; destination_id: Optional[str] = None; days: int = 3
    travellers: int = 2; budget: int = 60000; start_date: Optional[str] = None; interests: List[str] = []
class AutoReplanIn(BaseModel):
    trigger: str = "weather"  # weather | budget | transport
class SolverIn(BaseModel):
    destination_id: str = "goa"; days: int = 3; travellers: int = 2; budget: int = 60000
    hotel_category: str = "mid"; accessibility: bool = False; max_hours: float = 8.5
    max_ticket_cost: Optional[int] = None
class PackingIn(BaseModel):
    destination_id: str; days: int = 3; activity_tags: List[str] = []; month: Optional[int] = None
class ScamIn(BaseModel):
    text: str; claimed_price_inr: Optional[int] = None; destination_id: Optional[str] = None
class WatcherIn(BaseModel):
    user_id: str = "demo@travelgenie.ai"; item_type: str; destination_id: str; item_name: str
    target_price_inr: Optional[int] = None; hotel_category: Optional[str] = None
class ObservationIn(BaseModel):
    price_inr: Optional[int] = None; note: str = ""
class JournalIn(BaseModel):
    trip_id: Optional[str] = None; user_id: str = "demo@travelgenie.ai"; title: str
    notes: str = ""; photo_url: Optional[str] = None; date: Optional[str] = None; mood: Optional[str] = None
class BookingIn(BaseModel):
    trip_id: Optional[str] = None; booking_type: str = "Hotel"; provider: str = ""; reference: str
    amount_inr: Optional[int] = None; status: str = "planned"; cancellation_deadline: Optional[str] = None
    refund_policy: str = ""; notes: str = ""
class LocationIn(BaseModel):
    user_id: str; lat: float; lng: float; consent: bool = False

# --- 2026 guidelines: Modules I, II, IV, V ---
class UninformedIn(BaseModel):
    origin_city: str = "Pune"
    destination_city: str = "Jaipur"
    dls_limit: int = Field(default=2, ge=0, le=8)
class InferenceIn(BaseModel):
    origin: str = "Delhi"
    destination_id: Optional[str] = "jaipur"
    traveller_type: str = "family"
    interests: List[str] = []
    budget: int = Field(default=80000, ge=1000)
    days: int = Field(default=4, ge=1, le=30)
    travellers: int = Field(default=2, ge=1, le=50)
    start_date: Optional[str] = None
    query: str = "TopRecommendation(?d)"
