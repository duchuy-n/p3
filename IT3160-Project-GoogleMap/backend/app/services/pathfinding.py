"""
Pathfinding Service
Implements A* algorithm with In-Memory Graph and KD-Tree for high performance
"""
import logging
import heapq
import math
import threading
from collections import defaultdict
from typing import List, Tuple, Dict, Optional
from scipy.spatial import KDTree
from app.database import get_db_connection
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# Named constants
PIXEL_TO_METER_RATIO = 0.25
BLOCKED_COST_THRESHOLD = 100000
VALID_VEHICLE_TYPES = {'car', 'foot'}


class PathfindingService:
    """Service for pathfinding operations using A* algorithm"""
    
    def __init__(self):
        # Cấu trúc dữ liệu: Lưu trữ 2 đồ thị riêng biệt
        self.graphs = {
            'car': {'nodes': {}, 'adj_list': {}, 'original_weights': {}, 'current_weights': {}},
            'foot': {'nodes': {}, 'adj_list': {}, 'original_weights': {}, 'current_weights': {}}
        }
        # KD-Trees cho tìm node gần nhất O(log N)
        self.kd_trees = {}
        self.kd_tree_ids = {}  # Mapping index → node_id
        
        self.vehicle_types = list(VALID_VEHICLE_TYPES)
        
        # Tải dữ liệu 1 lần duy nhất khi khởi động
        self.load_graph_from_db()
    
    def load_graph_from_db(self):
        """Load graph from database into RAM (Run once on startup)"""
        try:
            logger.info("Loading graph from Disk to Memory...")
            with get_db_connection() as conn:
                cursor = conn.cursor()
                for v_type in self.vehicle_types:
                    # Validate vehicle type against whitelist (prevent SQL injection)
                    if v_type not in VALID_VEHICLE_TYPES:
                        logger.warning("Invalid vehicle type '%s', skipping.", v_type)
                        continue
                    
                    # Load nodes
                    table_nodes = f"nodes_{v_type}"
                    cursor.execute(f"SELECT id, x, y FROM {table_nodes}")
                    nodes = cursor.fetchall()
                    
                    graph = self.graphs[v_type]
                    
                    for node in nodes:
                        nid = node['id']
                        graph['nodes'][nid] = (node['x'], settings.MAP_HEIGHT - node['y'])
                        graph['adj_list'][nid] = []
                    
                    # Load edges
                    table_edges = f"edges_{v_type}"
                    cursor.execute(f"SELECT node_from, node_to, weight FROM {table_edges}")
                    edges = cursor.fetchall()
                    
                    for edge in edges:
                        u = edge['node_from']
                        v = edge['node_to']
                        w = edge['weight']
                        
                        if u in graph['nodes'] and v in graph['nodes']:
                            graph['adj_list'][u].append(v)
                            graph['original_weights'][(u, v)] = w
                
                    # Khởi tạo trọng số hiện tại bằng trọng số gốc
                    graph['current_weights'] = graph['original_weights'].copy()
                    
                    # Build KD-Tree cho tìm node gần nhất O(log N)
                    self._build_kd_tree(v_type)
                    
                    logger.info(
                        "Loaded %s graph: %d nodes, %d edges",
                        v_type, len(graph['nodes']), len(graph['original_weights'])
                    )
        except Exception as e:
            logger.error("Failed to load graph from database: %s", e)
            raise RuntimeError(f"Cannot load graph data: {e}") from e

    def _build_kd_tree(self, vehicle_type: str):
        """Build KD-Tree for fast nearest-node lookup O(log N)"""
        graph = self.graphs[vehicle_type]
        node_ids = list(graph['nodes'].keys())
        coords = [graph['nodes'][nid] for nid in node_ids]
        
        if coords:
            self.kd_trees[vehicle_type] = KDTree(coords)
            self.kd_tree_ids[vehicle_type] = node_ids
            logger.info("Built KD-Tree for %s: %d points", vehicle_type, len(coords))

    # --- CÁC HÀM SCENARIO SERVICE GỌI ---
    
    def update_weight_in_ram(self, u: int, v: int, penalty: float, vehicle_type: str):
        """
        Cập nhật trọng số trực tiếp trong RAM.
        Được gọi bởi ScenarioService. KHÔNG CHẠM VÀO DB.
        """
        if vehicle_type in self.graphs:
            current_weights = self.graphs[vehicle_type]['current_weights']
            if (u, v) in current_weights:
                current_weights[(u, v)] *= penalty

    def reset_weights_in_ram(self):
        """
        Khôi phục trọng số về trạng thái gốc.
        Chỉ mất O(N) rất nhanh, không cần đọc lại DB.
        """
        for v_type in self.vehicle_types:
            self.graphs[v_type]['current_weights'] = self.graphs[v_type]['original_weights'].copy()
        logger.info("Graph weights reset to original.")

    # --- CÁC HÀM LOGIC A* ---

    def heuristic(self, node_id: int, goal_id: int, nodes_map: Dict) -> float:
        if node_id not in nodes_map or goal_id not in nodes_map:
            return float('inf')
        
        x1, y1 = nodes_map[node_id]
        x2, y2 = nodes_map[goal_id]
        
        return math.hypot(x2 - x1, y2 - y1)
    
    def find_nearest_node(self, x: float, y: float, vehicle_type: str) -> Optional[int]:
        """Find nearest node using KD-Tree — O(log N) instead of O(N)"""
        if vehicle_type not in self.kd_trees:
            return None
        
        kd_tree = self.kd_trees[vehicle_type]
        node_ids = self.kd_tree_ids[vehicle_type]
        
        if not node_ids:
            return None
        
        _, idx = kd_tree.query([x, y])
        return node_ids[idx]
    
    def a_star(self, start_id: int, goal_id: int, vehicle_type: str, speed: float) -> Optional[Dict]:
        if vehicle_type not in self.graphs:
            return None
            
        graph = self.graphs[vehicle_type]
        nodes = graph['nodes']
        
        if start_id not in nodes or goal_id not in nodes:
            return None
        
        open_set = [(0, start_id)]
        came_from = {}
        
        # Dùng defaultdict thay vì khởi tạo cho TẤT CẢ nodes
        g_score = defaultdict(lambda: float('inf'))
        g_score[start_id] = 0
        
        f_score = defaultdict(lambda: float('inf'))
        f_score[start_id] = self.heuristic(start_id, goal_id, nodes)
        
        closed_set = set()
        
        while open_set:
            current_f, current = heapq.heappop(open_set)
            
            if current == goal_id:
                return self._reconstruct_path(came_from, current, vehicle_type, speed)
            
            if current in closed_set:
                continue
            
            closed_set.add(current)
            
            for neighbor in graph['adj_list'].get(current, []):
                if neighbor in closed_set:
                    continue
                
                edge_weight = graph['current_weights'].get((current, neighbor), float('inf'))
                
                tentative_g = g_score[current] + edge_weight
                
                if tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self.heuristic(neighbor, goal_id, nodes)
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))
        
        return None
    
    def _reconstruct_path(self, came_from: Dict, current: int, vehicle_type: str, speed: float) -> Dict:
        graph = self.graphs[vehicle_type]
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        
        path_coords = []
        total_distance_physical = 0
        total_cost_weighted = 0
        
        for i, node_id in enumerate(path):
            x, y = graph['nodes'][node_id]
            path_coords.append({'node_id': node_id, 'x': x, 'y': y})
            
            if i < len(path) - 1:
                next_node = path[i+1]
                
                # Khoảng cách vật lý (trọng số gốc)
                w_orig = graph['original_weights'].get((node_id, next_node), 0)
                total_distance_physical += w_orig
                
                # Chi phí thực tế (trọng số hiện tại, có mưa/tắc)
                w_curr = graph['current_weights'].get((node_id, next_node), 0)
                total_cost_weighted += w_curr
        
        if speed <= 0:
            speed = 1
        
        # Chuyển đổi pixel → mét
        total_distance_physical *= PIXEL_TO_METER_RATIO
        total_cost_weighted *= PIXEL_TO_METER_RATIO
        time_cost = round(total_cost_weighted / speed, 2)
        
        if total_cost_weighted > BLOCKED_COST_THRESHOLD:
            time_cost = "Blocked"
            
        return {
            'path': path_coords,
            'node_ids': path,
            'distance': round(total_distance_physical, 2),
            'cost': time_cost,
            'nodes': len(path)
        }
    
    def find_path(self, start_x: float, start_y: float, end_x: float, end_y: float, vehicle_type: str, speed: float) -> Optional[Dict]:
        if vehicle_type not in self.graphs:
            return None
            
        start_node = self.find_nearest_node(start_x, start_y, vehicle_type)
        end_node = self.find_nearest_node(end_x, end_y, vehicle_type)
        
        if start_node is None or end_node is None:
            return None
        
        if start_node == end_node:
            x, y = self.graphs[vehicle_type]['nodes'][start_node]
            return {
                'path': [{'node_id': start_node, 'x': x, 'y': y}],
                'node_ids': [start_node],
                'distance': 0, 'cost': 0, 'nodes': 1
            }
        
        return self.a_star(start_node, end_node, vehicle_type, speed)
    
    def reload_graph(self):
        self.graphs = {
            'car': {'nodes': {}, 'adj_list': {}, 'original_weights': {}, 'current_weights': {}},
            'foot': {'nodes': {}, 'adj_list': {}, 'original_weights': {}, 'current_weights': {}}
        }
        self.kd_trees = {}
        self.kd_tree_ids = {}
        self.load_graph_from_db()


# Thread-safe Singleton
_pathfinding_service = None
_pathfinding_lock = threading.Lock()

def get_pathfinding_service() -> PathfindingService:
    global _pathfinding_service
    if _pathfinding_service is None:
        with _pathfinding_lock:
            if _pathfinding_service is None:
                _pathfinding_service = PathfindingService()
    return _pathfinding_service