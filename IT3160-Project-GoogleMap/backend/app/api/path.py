"""
Pathfinding API Endpoints
"""
import logging
from fastapi import APIRouter, HTTPException, Query
from app.services.pathfinding import get_pathfinding_service
from app.database import get_db_connection
from app.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["Pathfinding"])

settings = get_settings()


@router.get("/path")
async def find_path(
    start_x: float = Query(..., description=f"Starting X coordinate (0-{settings.MAP_WIDTH})", ge=0, le=settings.MAP_WIDTH),
    start_y: float = Query(..., description=f"Starting Y coordinate (0-{settings.MAP_HEIGHT})", ge=0, le=settings.MAP_HEIGHT),
    end_x: float = Query(..., description=f"Ending X coordinate (0-{settings.MAP_WIDTH})", ge=0, le=settings.MAP_WIDTH),
    end_y: float = Query(..., description=f"Ending Y coordinate (0-{settings.MAP_HEIGHT})", ge=0, le=settings.MAP_HEIGHT),
    vehicle: str = Query("foot", description="Vehicle type: 'car' or 'foot'"),
    speed: float = Query(1.0, description="Speed of vehicle (m/s)")
):
    """
    Find optimal path between two points using A* algorithm
    
    - **start_x, start_y**: Starting coordinates in pixels
    - **end_x, end_y**: Ending coordinates in pixels
    
    Returns path information including:
    - path: List of nodes with coordinates
    - distance: Total distance in pixels
    - cost: Calculated cost (distance + penalties)
    - nodes: Number of nodes in path
    """
    # Get pathfinding service
    service = get_pathfinding_service()
    
    # Find path
    result = service.find_path(start_x, start_y, end_x, end_y, vehicle, speed)
    
    if result is None:
        raise HTTPException(
            status_code=404,
            detail="No path found between the specified points. Make sure both points are near valid nodes."
        )
    
    return result


@router.post("/path/reload")
async def reload_graph():
    """
    Reload graph from database
    Call this after updating edge weights or scenarios
    """
    service = get_pathfinding_service()
    service.reload_graph()
    
    return {
        "message": "Graph reloaded successfully",
    }

@router.get("/nodes", tags=["nodes"])
async def get_all_nodes():
    """
    Lấy danh sách tất cả các node (điểm) có trong cơ sở dữ liệu.
    """
    try:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, x, y FROM nodes")
            
            nodes = [dict(row) for row in cursor.fetchall()]
            
            return {"nodes": nodes}
            
    except Exception as e:
        logger.error("Error fetching nodes: %s", e)
        raise HTTPException(status_code=500, detail="Internal server error while fetching nodes")
