from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.simulation import SimulationRequest, SimulationResponse
from app.services.simulation.engine import SimulationEngine

router = APIRouter(prefix="/api/v1", tags=["Simulation"])


@router.post("/simulation", response_model=SimulationResponse)
def run_simulation(request: SimulationRequest, db: Session = Depends(get_db_session)):
    engine = SimulationEngine(db)
    return engine.run(request)
