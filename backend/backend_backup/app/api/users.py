# users.py - User management endpoints
from fastapi import APIRouter, HTTPException, Depends
from typing import Optional, List
from decimal import Decimal

from ...services.user_service import UserService
from ...services.trading_service import TradingService
from ...models.schemas import (
    UserCreateRequest, UserUpdateRequest, UserResponse, UserContextResponse,
    OrderRequest, OrderResponse, PositionInfo, PortfolioSummary,
    TradeActionRequest, TradeActionResponse
)

# Create router
router = APIRouter(prefix="/api/users", tags=["User Management"])

# Initialize services
user_service = UserService()
trading_service = TradingService()

# Dependency injection
def get_user_service() -> UserService:
    """Get user service dependency."""
    return user_service

def get_trading_service() -> TradingService:
    """Get trading service dependency."""
    return trading_service

@router.post("/", response_model=UserResponse)
async def create_user(
    user_request: UserCreateRequest,
    user_svc: UserService = Depends(get_user_service)
):
    """
    Create a new user.
    
    Args:
        user_request: User creation data
        user_svc: User service dependency
        
    Returns:
        Created user information
    """
    try:
        user_context = user_svc.create_user(
            user_id=user_request.user_id,
            email=user_request.email,
            name=user_request.name,
            equity=user_request.equity,
            risk_tolerance=user_request.risk_tolerance
        )
        
        if not user_context:
            raise HTTPException(status_code=400, detail="Failed to create user")
        
        # Get user data for response
        user_data = user_svc.users_repo.get_user(user_request.user_id)
        return UserResponse(**user_data)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating user: {str(e)}")

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    user_svc: UserService = Depends(get_user_service)
):
    """
    Get user information.
    
    Args:
        user_id: User identifier
        user_svc: User service dependency
        
    Returns:
        User information
    """
    try:
        user_data = user_svc.users_repo.get_user(user_id)
        if not user_data:
            raise HTTPException(status_code=404, detail="User not found")
        
        return UserResponse(**user_data)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting user: {str(e)}")

@router.put("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_request: UserUpdateRequest,
    user_svc: UserService = Depends(get_user_service)
):
    """
    Update user information.
    
    Args:
        user_id: User identifier
        user_request: User update data
        user_svc: User service dependency
        
    Returns:
        Updated user information
    """
    try:
        # Check if user exists
        if not user_svc.users_repo.user_exists(user_id):
            raise HTTPException(status_code=404, detail="User not found")
        
        # Update user
        update_data = user_request.dict(exclude_unset=True)
        user_data = user_svc.users_repo.update_user(user_id, **update_data)
        
        if not user_data:
            raise HTTPException(status_code=400, detail="Failed to update user")
        
        return UserResponse(**user_data)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating user: {str(e)}")

@router.get("/{user_id}/context", response_model=UserContextResponse)
async def get_user_context(
    user_id: str,
    user_svc: UserService = Depends(get_user_service)
):
    """
    Get user context for recommendations.
    
    Args:
        user_id: User identifier
        user_svc: User service dependency
        
    Returns:
        User context information
    """
    try:
        user_context = user_svc.load_user_context(user_id)
        if not user_context:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Convert to response format
        holdings = []
        for ticker, position in user_context.holdings.items():
            holdings.append(PositionInfo(
                ticker=position.ticker,
                shares=position.shares,
                entry_price=position.entry_price,
                entry_date=position.entry_date,
                highest_close=position.highest_close,
                trail_sl=position.trail_sl
            ))
        
        return UserContextResponse(
            user_id=user_context.user_id,
            equity=user_context.equity,
            holdings=holdings,
            watchlist=user_context.watchlist,
            risk_per_trade_bps=user_context.risk_per_trade_bps,
            max_positions=user_context.max_positions
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting user context: {str(e)}")

@router.get("/{user_id}/portfolio", response_model=PortfolioSummary)
async def get_portfolio(
    user_id: str,
    user_svc: UserService = Depends(get_user_service)
):
    """
    Get user portfolio summary.
    
    Args:
        user_id: User identifier
        user_svc: User service dependency
        
    Returns:
        Portfolio summary
    """
    try:
        # Get user summary
        summary = user_svc.get_user_summary(user_id)
        if not summary:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Get holdings
        holdings_data = user_svc.holdings_repo.get_holdings(user_id)
        holdings = []
        
        for holding in holdings_data:
            holdings.append(PositionInfo(
                ticker=holding['ticker'],
                shares=int(holding['shares_owned']),
                entry_price=float(holding['average_cost_basis']),
                entry_date=holding['last_updated'],
                highest_close=float(holding['current_value'] or holding['total_cost']),
                current_value=float(holding['current_value']) if holding['current_value'] else None,
                unrealized_pnl=float(holding['unrealized_pnl']) if holding['unrealized_pnl'] else None,
                unrealized_pnl_percent=float(holding['unrealized_pnl_percent']) if holding['unrealized_pnl_percent'] else None
            ))
        
        return PortfolioSummary(
            user_id=user_id,
            total_positions=summary['portfolio']['total_positions'],
            total_value=summary['portfolio']['total_value'],
            total_cost=summary['portfolio']['total_cost'],
            total_pnl=summary['portfolio']['total_pnl'],
            total_pnl_percent=summary['portfolio']['total_pnl_percent'],
            holdings=holdings
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting portfolio: {str(e)}")

@router.post("/{user_id}/orders", response_model=OrderResponse)
async def place_order(
    user_id: str,
    order_request: OrderRequest,
    trading_svc: TradingService = Depends(get_trading_service)
):
    """
    Place an order for a user.
    
    Args:
        user_id: User identifier
        order_request: Order details
        trading_svc: Trading service dependency
        
    Returns:
        Created order information
    """
    try:
        order = trading_svc.place_order(
            user_id=user_id,
            ticker=order_request.ticker,
            side=order_request.side,
            qty=order_request.quantity,
            price=Decimal(str(order_request.price)),
            fees=Decimal(str(order_request.fees))
        )
        
        if not order:
            raise HTTPException(status_code=400, detail="Failed to place order")
        
        return OrderResponse(**order)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error placing order: {str(e)}")

@router.post("/{user_id}/trade", response_model=TradeActionResponse)
async def execute_trade_action(
    user_id: str,
    trade_request: TradeActionRequest,
    trading_svc: TradingService = Depends(get_trading_service)
):
    """
    Execute a trade action (buy, sell, close).
    
    Args:
        user_id: User identifier
        trade_request: Trade action details
        trading_svc: Trading service dependency
        
    Returns:
        Trade action result
    """
    try:
        if trade_request.action == "CLOSE":
            # Close entire position
            # TODO: Get current price from market data
            current_price = Decimal('100.00')  # Placeholder
            
            order = trading_svc.close_position(user_id, trade_request.ticker, current_price)
            
            if order:
                return TradeActionResponse(
                    success=True,
                    message=f"Position closed for {trade_request.ticker}",
                    order=OrderResponse(**order)
                )
            else:
                return TradeActionResponse(
                    success=False,
                    message=f"No position to close for {trade_request.ticker}"
                )
        
        elif trade_request.action in ["BUY", "SELL"]:
            if not trade_request.quantity:
                raise HTTPException(status_code=400, detail="Quantity required for BUY/SELL actions")
            
            # Use provided price or placeholder
            price = Decimal(str(trade_request.price)) if trade_request.price else Decimal('100.00')
            
            order = trading_svc.place_order(
                user_id=user_id,
                ticker=trade_request.ticker,
                side=trade_request.action,
                qty=trade_request.quantity,
                price=price
            )
            
            if order:
                return TradeActionResponse(
                    success=True,
                    message=f"{trade_request.action} order executed for {trade_request.ticker}",
                    order=OrderResponse(**order)
                )
            else:
                return TradeActionResponse(
                    success=False,
                    message=f"Failed to execute {trade_request.action} order for {trade_request.ticker}"
                )
        
        else:
            raise HTTPException(status_code=400, detail="Invalid trade action")
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error executing trade action: {str(e)}")

@router.get("/{user_id}/orders", response_model=List[OrderResponse])
async def get_order_history(
    user_id: str,
    ticker: Optional[str] = None,
    limit: int = 100,
    trading_svc: TradingService = Depends(get_trading_service)
):
    """
    Get order history for a user.
    
    Args:
        user_id: User identifier
        ticker: Optional ticker filter
        limit: Maximum number of orders to return
        trading_svc: Trading service dependency
        
    Returns:
        List of orders
    """
    try:
        orders = trading_svc.get_order_history(user_id, ticker, limit)
        return [OrderResponse(**order) for order in orders]
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting order history: {str(e)}")
