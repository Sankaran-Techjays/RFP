from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.historical_proposal import (
    HistoricalProposalCreate,
    HistoricalProposalUpdate,
    HistoricalProposalResponse
)
from app.models.historical_proposal import HistoricalProposal
from app.models.company import Company
from app.models.user import User
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/v1/proposals", tags=["proposals"])


def get_user_company(current_user: User, db: Session) -> Company:
    """Get the company for the current user, raise 400 if not found."""
    company = db.query(Company).filter(Company.user_id == current_user.id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User does not have a company profile. Please create a company first."
        )
    return company


@router.get("", response_model=list[HistoricalProposalResponse])
def list_proposals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all proposals for the user's company."""
    company = get_user_company(current_user, db)
    proposals = db.query(HistoricalProposal).filter(
        HistoricalProposal.company_id == company.id
    ).order_by(HistoricalProposal.created_at.desc()).all()
    return proposals


@router.post("", response_model=HistoricalProposalResponse, status_code=status.HTTP_201_CREATED)
def create_proposal(
    proposal_data: HistoricalProposalCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new historical proposal."""
    company = get_user_company(current_user, db)

    proposal = HistoricalProposal(
        **proposal_data.model_dump(),
        company_id=company.id
    )
    db.add(proposal)
    db.commit()
    db.refresh(proposal)
    return proposal


@router.get("/{proposal_id}", response_model=HistoricalProposalResponse)
def get_proposal(
    proposal_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a single proposal by ID."""
    company = get_user_company(current_user, db)

    proposal = db.query(HistoricalProposal).filter(
        HistoricalProposal.id == proposal_id,
        HistoricalProposal.company_id == company.id
    ).first()

    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found"
        )
    return proposal


@router.put("/{proposal_id}", response_model=HistoricalProposalResponse)
def update_proposal(
    proposal_id: UUID,
    proposal_data: HistoricalProposalUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update an existing proposal."""
    company = get_user_company(current_user, db)

    proposal = db.query(HistoricalProposal).filter(
        HistoricalProposal.id == proposal_id,
        HistoricalProposal.company_id == company.id
    ).first()

    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found"
        )

    update_data = proposal_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(proposal, field, value)

    db.commit()
    db.refresh(proposal)
    return proposal


@router.delete("/{proposal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_proposal(
    proposal_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a proposal."""
    company = get_user_company(current_user, db)

    proposal = db.query(HistoricalProposal).filter(
        HistoricalProposal.id == proposal_id,
        HistoricalProposal.company_id == company.id
    ).first()

    if not proposal:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proposal not found"
        )

    db.delete(proposal)
    db.commit()
    return None
