from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
from OpenGL.GLUT import GLUT_BITMAP_HELVETICA_18
import os
import sys
import math
import random
import time


start_line_z = 20
CAR_SIZE = 20
WHEEL_OFFSET = CAR_SIZE // 2
WHEEL_RADIUS = 3
WHEEL_LENGTH = 5
prev_player_z = None
pause_state = {
    "paused": False
}
ACCELERATION = 0.02      
DECELERATION = 0.03     
FRICTION = 0.01          


game_stats = {
    "distance": 0.0,         
    "enemies_hit": 0,         
    "powerups_collected": 0,  
}

_prev_dist_z = None
_last_hit_time = [0.0, 0.0, 0.0, 0.0] 


fireworks = []  
_firework_last_time = 0.0
_firework_last_spawn = 0.0


race_mgmt = {
    "race_start_time": None,
    "lap_start_time": None,
    "last_z": None,
    "wrong_way": False,
    "wrong_way_since": 0.0,

    
    "checkpoints_z": [],
    "checkpoint_radius": 60.0,
    "passed_checkpoints": set(),


    "last_lap_time": None,
    "best_lap_time": None,

   
    "player_place": 1,
        
    "race_elapsed": 0.0,
    "lap_elapsed": 0.0,
    "last_update_time": None,

}


cars = [
    { "pos": [0.0, 26.0, start_line_z - 10], "yaw": 0.0, "wheel_rot": 0.0,
      "color": (0.2, 0.6, 1.0), "hp": 100, "speed": 0.0, "max_speed": 0.85 },

    { "pos": [-40.0, 26.0, start_line_z - 20], "yaw": 0.0, "wheel_rot": 0.0,
      "color": (1.0, 0.0, 0.0), "hp": 100, "speed": 0.2, "max_speed": 0.65 },

    { "pos": [45.0, 26.0, start_line_z - 20], "yaw": 0.0, "wheel_rot": 0.0,
      "color": (0.0, 1.0, 0.0), "hp": 100, "speed": 0.3, "max_speed": 0.55 },

    { "pos": [-60.0, 26.0, start_line_z - 30], "yaw": 0.0, "wheel_rot": 0.0,
      "color": (1.0, 1.0, 0.0), "hp": 100, "speed": 0.4, "max_speed": 0.6 }
]


quadric = None
keys_pressed = set()


race_state = {
    "lap": 1,
    "total_laps": 3,
    "race_over": False,
    "player_crossed_finish": False,
    "player_before_finish": True,
    "game_over": False
}


camera_state = {
    "mode": 0,  
    "mode_names": ["Third-Person", "Third-Person Far", "Top-Down", "Cinematic"],
    "cinematic_timer": 0,
    "cinematic_angle": 0
}


powerup_state = {
    "active": None,  
    "shield_active": False,
    "spawn_timer": 0
}


player_effects = {
    "sliding": False,
    "slide_end_time": 0
}


track_segments = []
track_x_min = -120
track_x_max = 120
track_z_min = 0
track_z_max = 0
finish_line_z = 0


obstacles = []


powerups = []




def generate_track():
    
    
    global track_segments, track_x_min, track_x_max, track_z_min, track_z_max, finish_line_z
    track_segments = []
    segment_length = 100
    num_segments = 50

    for i in range(num_segments):
        z_start = i * segment_length
        z_end = (i + 1) * segment_length
        track_segments.append((( track_x_min, 0, z_start),
                               ( track_x_max, 0, z_start),
                               ( track_x_max, 0, z_end),
                               ( track_x_min, 0, z_end)))

    track_z_min = 0
    track_z_max = num_segments * segment_length
    finish_line_z = track_z_max - 200
    
    
    
    

def generate_obstacles():
    
    
    global obstacles
    obstacles = []
    
   
    for i in range(10, 45, 5):
        z_pos = i * 100
        
      
        if i % 10 == 0:
            obstacles.append({
                "pos": [random.uniform(-50, 50), 0, z_pos],
                "type": "barrier",
                "active": True
            })
            
       
        if i % 6 == 0:
            obstacles.append({
                "pos": [random.uniform(-50, 50), 0, z_pos + 30],
                "type": "cone",
                "active": True
            })

        
       
        if i % 7 == 0:
            obstacles.append({
                "pos": [random.uniform(-40, 40), 0.1, z_pos + 50],
                "type": "oil_slick",
                "active": True
            })
        
       
        if i % 8 == 0:
            obstacles.append({
                "pos": [0, 0, z_pos + 25],
                "type": "speed_bump",
                "active": True
            })

def generate_powerups():
    
    global powerups
    powerups = []
    
   
    types = ["speed_boost", "shield", "nitro", "repair", "time_freeze"]
    
    for i in range(15, 45, 6):
        z_pos = i * 100
        powerups.append({
            "pos": [random.uniform(-60, 60), 26, z_pos],
            "type": random.choice(types),
            "active": True,
            "respawn_time": 0
        })
        
def update_distance_covered():
    
    global _prev_dist_z
    z = cars[0]["pos"][2]
    if _prev_dist_z is None:
        _prev_dist_z = z
        return

    dz = z - _prev_dist_z
    _prev_dist_z = z

   
    if dz > 0:
        game_stats["distance"] += dz


def init_scene():
    
    
    global quadric
    glEnable(GL_DEPTH_TEST)
    glClearColor(0.1, 0.1, 0.15, 1.0)
    quadric = gluNewQuadric()
    gluQuadricNormals(quadric, GLU_SMOOTH)
    generate_track()
    global prev_player_z
    prev_player_z = cars[0]["pos"][2]

    generate_obstacles()
    generate_powerups()
    
 
    for car in cars:
        car["hp"] = 100
        
       
    now = time.time()
    race_mgmt["race_start_time"] = now
    race_mgmt["lap_start_time"] = now
    race_mgmt["last_z"] = cars[0]["pos"][2]
    race_mgmt["race_elapsed"] = 0.0
    race_mgmt["lap_elapsed"] = 0.0
    race_mgmt["last_update_time"] = now
    race_mgmt["wrong_way"] = False
    race_mgmt["wrong_way_since"] = 0.0
    race_mgmt["passed_checkpoints"] = set()
    race_mgmt["last_lap_time"] = None
    race_mgmt["best_lap_time"] = None
    race_mgmt["player_place"] = 1

   
    z1 = start_line_z + 300
    z2 = start_line_z + 900
    z3 = start_line_z + 1500
   
    race_mgmt["checkpoints_z"] = [z for z in [z1, z2, z3] if z < finish_line_z - 50]

   
    for i in range(1, len(cars)):
        cars[i]["lap"] = 1


def render_car(car):
    
    glPushMatrix()
    glTranslatef(*car["pos"])
    glRotatef(car["yaw"], 0, 1, 0)

   
    hp_factor = car["hp"] / 100.0
    damaged_color = tuple(c * (0.3 + 0.7 * hp_factor) for c in car["color"])
    
    
    if car == cars[0] and powerup_state["shield_active"]:
        glColor3f(0.3, 0.8, 1.0)
        glPushMatrix()
        glScalef(1.2, 0.8, 1.2)
        glutSolidCube(CAR_SIZE)
        glPopMatrix()

   
    glColor3f(*damaged_color)
    glutSolidCube(CAR_SIZE)


    glColor3f(0, 0, 0)
    for dx, dz in [(-WHEEL_OFFSET, -WHEEL_OFFSET), (WHEEL_OFFSET, -WHEEL_OFFSET), 
                   (-WHEEL_OFFSET, WHEEL_OFFSET), (WHEEL_OFFSET, WHEEL_OFFSET)]:
        glPushMatrix()
        glTranslatef(dx, -WHEEL_OFFSET, dz)
        glRotatef(car["wheel_rot"], 0, 0, 1)
        gluCylinder(quadric, WHEEL_RADIUS, WHEEL_RADIUS, WHEEL_LENGTH, 12, 1)
        glPopMatrix()

    
    glColor3f(1, 1, 0.8)
    for dx in [-10, 10]:
        glPushMatrix()
        glTranslatef(dx, 0, CAR_SIZE/2 + 5)
        gluSphere(quadric, 4, 8, 8)
        glPopMatrix()

    glPopMatrix()




def render_all_cars():
    for car in cars:
        if car["hp"] > 0:
            render_car(car)
            
            

def render_obstacles():
    for obs in obstacles:
        if not obs["active"]:
            continue
            
        glPushMatrix()
        glTranslatef(*obs["pos"])
        
        if obs["type"] == "barrier":
            glColor3f(0.8, 0.2, 0.2)
            glScalef(2.0, 1.0, 1.0)
            glutSolidCube(15)
        elif obs["type"] == "oil_slick":
            glColor3f(0.1, 0.1, 0.1)
            glBegin(GL_QUADS)
            glVertex3f(-10, 0, -10)
            glVertex3f(10, 0, -10)
            glVertex3f(10, 0, 10)
            glVertex3f(-10, 0, 10)
            glEnd()
        elif obs["type"] == "speed_bump":
            glColor3f(0.9, 0.9, 0.1)
            glScalef(8.0, 0.3, 1.5)
            glutSolidCube(10)
        elif obs["type"] == "cone":
            glColor3f(1.0, 0.5, 0.0)   
            glPushMatrix()
            glTranslatef(0, 8, 0)
            glRotatef(-90, 1, 0, 0)
            gluCylinder(quadric, 7, 0, 16, 12, 1)
            glPopMatrix()
        
        glPopMatrix()



def draw_tree(x, z):
    
    glPushMatrix()
    glTranslatef(x, 0, z)

 
    glColor3f(0.55, 0.27, 0.07)
    glPushMatrix()
    glTranslatef(0, 0, 0)
    glRotatef(-90, 1, 0, 0)
    gluCylinder(quadric, 5, 4, 40, 10, 10)
    glPopMatrix()

    
    glColor3f(0.1, 0.6, 0.1)
    glPushMatrix()
    glTranslatef(0, 45, 0)
    gluSphere(quadric, 18, 10, 10)
    glPopMatrix()

    glPopMatrix()


def draw_grandstand(x, z):
   
    glPushMatrix()
    glTranslatef(x, 0, z)
    glColor3f(0.6, 0.6, 0.6)

  
    for i in range(5):
        glPushMatrix()
        glTranslatef(0, 6 + i * 6, i * 18)    
        glScalef(6.0, 1.0, 2.5)              
        glutSolidCube(10)
        glPopMatrix()

    glPopMatrix()
    
    
    
    
def render_speedometer(w, h):
   
    cx = w - 140
    cy = 120
    radius = 55

    speed_kmh = abs(cars[0].get("speed", 0.0)) * 300.0
    if speed_kmh > 250:
        speed_kmh = 250.0

    glColor3f(1, 1, 1)

   
    glBegin(GL_LINE_LOOP)
    for i in range(0, 60):
        ang = (2 * math.pi) * (i / 60.0)
        glVertex2f(cx + math.cos(ang) * radius, cy + math.sin(ang) * radius)
    glEnd()

    
    start_ang = -120.0
    end_ang = 120.0

    for v in range(0, 251, 25):
        t = v / 250.0
        deg = start_ang + (end_ang - start_ang) * t
        a = math.radians(deg)
        tick_len = 12 if (v % 50 == 0) else 7

        x1 = cx + math.cos(a) * (radius - tick_len)
        y1 = cy + math.sin(a) * (radius - tick_len)
        x2 = cx + math.cos(a) * radius
        y2 = cy + math.sin(a) * radius

        glBegin(GL_LINES)
        glVertex2f(x1, y1)
        glVertex2f(x2, y2)
        glEnd()

    
    t = speed_kmh / 250.0
    deg = start_ang + (end_ang - start_ang) * t
    a = math.radians(deg)

    nx = cx + math.cos(a) * (radius - 15)
    ny = cy + math.sin(a) * (radius - 15)

    glColor3f(1, 0.2, 0.2)
    glBegin(GL_LINES)
    glVertex2f(cx, cy)
    glVertex2f(nx, ny)
    glEnd()

    glColor3f(1, 1, 1)
    draw_text(cx - 35, cy - 80, f"{speed_kmh:5.0f} km/h")


def render_active_powerup_icon(w, h):
    
    icon_x = w - 230
    icon_y = h - 80
    icon_size = 18

    active_type = None
    if powerup_state.get("active"):
        active_type = powerup_state["active"]["type"]
    elif powerup_state.get("shield_active"):
        active_type = "shield"

    if not active_type:
        return

    if active_type == "speed_boost":
        r, g, b = (0.2, 0.4, 1.0)
    elif active_type == "shield":
        r, g, b = (0.2, 1.0, 0.4)
    elif active_type == "nitro":
        r, g, b = (1.0, 0.2, 0.2)
    elif active_type == "repair":
        r, g, b = (1.0, 1.0, 0.2)
    elif active_type == "time_freeze":
        r, g, b = (0.2, 1.0, 1.0)
    else:
        r, g, b = (1.0, 1.0, 1.0)

    glColor3f(r, g, b)
    glBegin(GL_QUADS)
    glVertex2f(icon_x, icon_y)
    glVertex2f(icon_x + icon_size, icon_y)
    glVertex2f(icon_x + icon_size, icon_y + icon_size)
    glVertex2f(icon_x, icon_y + icon_size)
    glEnd()

    glColor3f(1, 1, 1)
    draw_text(icon_x + icon_size + 10, icon_y + 2, f"{active_type}")


def draw_start_arch():
    
    z = start_line_z - 5  
    arch_height = 60
    arch_width = 80
    pillar_thickness = 10

    
    glColor3f(0.8, 0.8, 0.8)
    glPushMatrix()
    glTranslatef(-arch_width, arch_height / 2, z)
    glScalef(1.0, arch_height / pillar_thickness, 1.0)
    glutSolidCube(pillar_thickness)
    glPopMatrix()


    glPushMatrix()
    glTranslatef(arch_width, arch_height / 2, z)
    glScalef(1.0, arch_height / pillar_thickness, 1.0)
    glutSolidCube(pillar_thickness)
    glPopMatrix()

  
    glColor3f(0.9, 0.2, 0.2)
    glPushMatrix()
    glTranslatef(0, arch_height + 5, z)
    glScalef((arch_width * 2) / pillar_thickness, 1.0, 1.0)
    glutSolidCube(pillar_thickness)
    glPopMatrix()


def draw_finish_line_checkered():
    
    square = 10  
    z0 = finish_line_z
    z1 = finish_line_z + 20  

    glBegin(GL_QUADS)
    z = z0
    row = 0
    while z < z1:
        x = track_x_min
        col = 0
        while x < track_x_max:
            if (row + col) % 2 == 0:
                glColor3f(1, 1, 1)
            else:
                glColor3f(0, 0, 0)

            glVertex3f(x, 0.11, z)
            glVertex3f(min(x + square, track_x_max), 0.11, z)
            glVertex3f(min(x + square, track_x_max), 0.11, min(z + square, z1))
            glVertex3f(x, 0.11, min(z + square, z1))

            x += square
            col += 1
        z += square
        row += 1
    glEnd()


def render_decorations():
    
    draw_start_arch()

    for z in range(200, int(track_z_max), 200):
        draw_tree(track_x_min - 8, z)
        draw_tree(track_x_max + 8, z)
    
    for z in [start_line_z + 120, start_line_z + 220, finish_line_z - 250]:
        draw_grandstand(track_x_min - 90, z)
        draw_grandstand(track_x_max + 90, z)

    
    draw_finish_line_checkered()




def render_powerups():
    
    
    
    current_time = time.time()
    
    for pu in powerups:
        if not pu["active"]:
            if current_time >= pu["respawn_time"]:
                pu["active"] = True
            else:
                continue
        
        glPushMatrix()
        glTranslatef(*pu["pos"])
        
        
        glRotatef(current_time * 100 % 360, 0, 1, 0)
        
        if pu["type"] == "speed_boost":
            glColor3f(0.2, 0.4, 1.0)
        elif pu["type"] == "shield":
            glColor3f(0.2, 1.0, 0.4)
        elif pu["type"] == "nitro":
            glColor3f(1.0, 0.2, 0.2)
        elif pu["type"] == "repair":
            glColor3f(1.0, 1.0, 0.2)
        elif pu["type"] == "time_freeze":
            glColor3f(0.2, 1.0, 1.0)
        
        gluSphere(quadric, 8, 12, 12)
        glPopMatrix()




def render_track():
    
    glColor3f(0.15, 0.15, 0.15)
    glBegin(GL_QUADS)
    for quad in track_segments:
        for v in quad:
            glVertex3f(*v)
    glEnd()

    
    for i in range(0, len(track_segments), 3):
        z_pos = i * 100
        glColor3f(1, 0, 0)
        glPushMatrix()
        glTranslatef(track_x_min - 10, 0, z_pos)
        glutSolidCube(20)
        glPopMatrix()

        glColor3f(0, 0, 1)
        glPushMatrix()
        glTranslatef(track_x_max + 10, 0, z_pos)
        glutSolidCube(20)
        glPopMatrix()

    
    glColor3f(1, 1, 1)
    glBegin(GL_QUADS)
    glVertex3f(track_x_min, 0.1, start_line_z)
    glVertex3f(track_x_max, 0.1, start_line_z)
    glVertex3f(track_x_max, 0.1, start_line_z + 2)
    glVertex3f(track_x_min, 0.1, start_line_z + 2)
    glEnd()

    
    glColor3f(1, 0, 0)
    glBegin(GL_QUADS)
    glVertex3f(track_x_min, 0.1, finish_line_z)
    glVertex3f(track_x_max, 0.1, finish_line_z)
    glVertex3f(track_x_max, 0.1, finish_line_z + 10)
    glVertex3f(track_x_min, 0.1, finish_line_z + 10)
    glEnd()





def draw_text(x, y, text):
    
    
    viewport = glGetIntegerv(GL_VIEWPORT)
    w, h = viewport[2], viewport[3]
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, w, 0, h)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glColor3f(1, 1, 1)
    glRasterPos2i(int(x), int(y))
    for ch in str(text):
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)
    





def render_minimap(w, h):
   
    glDisable(GL_DEPTH_TEST)
    map_w = 150
    map_h = 150
    pad = 10

    x0 = w - map_w - pad
    y0 = h - map_h - pad

  
    glColor3f(0.05, 0.05, 0.08)
    glBegin(GL_QUADS)
    glVertex2f(x0, y0)
    glVertex2f(x0 + map_w, y0)
    glVertex2f(x0 + map_w, y0 + map_h)
    glVertex2f(x0, y0 + map_h)
    glEnd()

    
    m = 12
    ix0 = x0 + m
    iy0 = y0 + m
    ix1 = x0 + map_w - m
    iy1 = y0 + map_h - m

    
    wx0, wx1 = track_x_min, track_x_max
    wz0, wz1 = track_z_min, track_z_max if track_z_max > track_z_min else track_z_min + 1

    def world_to_map(x, z):
        nx = (x - wx0) / (wx1 - wx0) if wx1 != wx0 else 0
        nz = (z - wz0) / (wz1 - wz0) if wz1 != wz0 else 0
        nx = max(0, min(1, nx))
        nz = max(0, min(1, nz))
        sx = ix0 + nx * (ix1 - ix0)
        sy = iy0 + nz * (iy1 - iy0)
        return sx, sy

   
    road_margin = 20  
    rx0 = ix0 + road_margin
    rx1 = ix1 - road_margin
    t = 4            

    glColor3f(0.35, 0.35, 0.35)

   
    glBegin(GL_QUADS)
    glVertex2f(rx0 - t, iy0)
    glVertex2f(rx0 + t, iy0)
    glVertex2f(rx0 + t, iy1)
    glVertex2f(rx0 - t, iy1)
    glEnd()

    
    glBegin(GL_QUADS)
    glVertex2f(rx1 - t, iy0)
    glVertex2f(rx1 + t, iy0)
    glVertex2f(rx1 + t, iy1)
    glVertex2f(rx1 - t, iy1)
    glEnd()

    
    dash_h = 12
    gap = 10
    cx = (rx0 + rx1) / 2.0
    glColor3f(0.5, 0.5, 0.5)

    y = iy0
    while y < iy1:
        glBegin(GL_QUADS)
        glVertex2f(cx - 2, y)
        glVertex2f(cx + 2, y)
        glVertex2f(cx + 2, min(y + dash_h, iy1))
        glVertex2f(cx - 2, min(y + dash_h, iy1))
        glEnd()
        y += dash_h + gap

    
   
    glColor3f(1.0, 1.0, 0.2)
    dot_size = 4  
    for cp_z in race_mgmt["checkpoints_z"]:
       
        cx, cy = world_to_map(0.0, cp_z)

        glBegin(GL_QUADS)
        glVertex2f(cx - dot_size, cy - dot_size)
        glVertex2f(cx + dot_size, cy - dot_size)
        glVertex2f(cx + dot_size, cy + dot_size)
        glVertex2f(cx - dot_size, cy + dot_size)
        glEnd()



  
    for i in range(1, len(cars)):
        car = cars[i]
        if car["hp"] <= 0:
            continue
        ox, oy = world_to_map(car["pos"][0], car["pos"][2])
        glColor3f(1.0, 0.2, 0.2)
        glBegin(GL_QUADS)
        glVertex2f(ox - 3, oy - 3)
        glVertex2f(ox + 3, oy - 3)
        glVertex2f(ox + 3, oy + 3)
        glVertex2f(ox - 3, oy + 3)
        glEnd()


    px, py = world_to_map(cars[0]["pos"][0], cars[0]["pos"][2])

    glColor3f(1, 1, 1)
    glBegin(GL_LINE_LOOP)
    glVertex2f(px - 6, py - 6)
    glVertex2f(px + 6, py - 6)
    glVertex2f(px + 6, py + 6)
    glVertex2f(px - 6, py + 6)
    glEnd()

    glColor3f(0.2, 1.0, 0.2)
    glBegin(GL_QUADS)
    glVertex2f(px - 4, py - 4)
    glVertex2f(px + 4, py - 4)
    glVertex2f(px + 4, py + 4)
    glVertex2f(px - 4, py + 4)
    glEnd()

    
    draw_text(x0 + 8, y0 + 8, f"PX:{cars[0]['pos'][0]:.1f} PZ:{cars[0]['pos'][2]:.1f}")
    glEnable(GL_DEPTH_TEST)
    
    
    
def render_hud():
    
    w, h = 800, 600

    player = cars[0]

    
    draw_text(10, h - 260, f"Moved: {player['pos'][2]:.1f}  Finish Line: {finish_line_z:.1f}")

    
    draw_text(10, h - 30, f"Lap: {race_state['lap']}/{race_state['total_laps']}")

    
    draw_text(10, h - 60, f"Camera: {camera_state['mode_names'][camera_state['mode']]} (C to change)")

    
    hp = player["hp"]
    bar_width = int(200 * (hp / 100.0))

    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    gluOrtho2D(0, w, 0, h)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    
    render_minimap(w, h)
    render_speedometer(w, h)
    render_active_powerup_icon(w, h)

    
    if hp > 60:
        glColor3f(0, 1, 0)
    elif hp > 30:
        glColor3f(1, 1, 0)
    else:
        glColor3f(1, 0, 0)

    glBegin(GL_QUADS)
    glVertex2f(10, h - 90)
    glVertex2f(10 + bar_width, h - 90)
    glVertex2f(10 + bar_width, h - 110)
    glVertex2f(10, h - 110)
    glEnd()

    
    if pause_state["paused"]:
        glDisable(GL_DEPTH_TEST)

        glColor3f(0.1, 0.1, 0.1)
        glBegin(GL_QUADS)
        glVertex2f(0, 0)
        glVertex2f(w, 0)
        glVertex2f(w, h)
        glVertex2f(0, h)
        glEnd()

        glEnable(GL_DEPTH_TEST)

        draw_text(w//2 - 50, h//2 + 30, "PAUSED")
        draw_text(w//2 - 90, h//2, "R : Resume")
        draw_text(w//2 - 90, h//2 - 30, "SPACE : Restart")
        draw_text(w//2 - 90, h//2 - 60, "P : Pause")

    
    is_victory = race_state["race_over"] and (race_mgmt["player_place"] == 1) and (not race_state["game_over"])
    is_game_over = race_state["game_over"] or (race_state["race_over"] and (race_mgmt["player_place"] == 4))

    if is_victory:
        render_fireworks_2d()
        draw_text(w//2 - 80, h//2 + 80, "VICTORY!")

        elapsed = None
        if race_mgmt["race_start_time"]:
            elapsed = time.time() - race_mgmt["race_start_time"]

        draw_text(w//2 - 80, h//2 + 40, f"Final Time: {fmt_mmss_mmm(elapsed)}")
        draw_text(w//2 - 100, h//2 + 15, f"Best Lap:  {fmt_mmss_mmm(race_mgmt['best_lap_time'])}")
        draw_text(w//2 - 100, h//2 - 10, f"Position: {race_mgmt['player_place']}/4")
        draw_text(w//2 - 100, h//2 - 50, "Press ESC to exit")

    elif is_game_over:
        draw_text(w//2 - 80, h//2 + 80, "RACE OVER")
        draw_text(w//2 - 100, h//2 + 50, f"Distance Covered: {game_stats['distance']:.0f}")
        draw_text(w//2 - 100, h//2 + 25, f"Enemies Hit:      {game_stats['enemies_hit']}")
        draw_text(w//2 - 100, h//2 - 20, f"Power-ups Collected: {game_stats['powerups_collected']}")
        draw_text(w//2 - 100, h//2 - 60, "Press ESC to exit")

    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

    draw_text(10, h - 140, f"HP: {hp}/100")
    draw_text(10, h - 210, f"Position: {race_mgmt['player_place']}/4")

    if race_mgmt["race_start_time"]:
        elapsed = time.time() - race_mgmt["race_start_time"]
        draw_text(10, h - 240, f"Race Time: {race_mgmt['race_elapsed']:.3f}s")

    if race_mgmt["last_lap_time"] is not None:
        draw_text(10, h - 270, f"Last Lap: {race_mgmt['last_lap_time']:.3f}s")

    if race_mgmt["best_lap_time"] is not None:
        draw_text(10, h - 300, f"Best Lap: {race_mgmt['best_lap_time']:.3f}s")

    if race_mgmt["wrong_way"]:
        draw_text(w//2 - 80, h - 60, "WRONG WAY!")

    if powerup_state["active"]:
        remaining = max(0, powerup_state["active"]["end_time"] - time.time())
        draw_text(10, h - 170, f"Power-up: {powerup_state['active']['type']} ({remaining:.1f}s)")

    if powerup_state["shield_active"]:
        draw_text(10, h - 180, "SHIELD ACTIVE")


    


def setup_camera():

    player = cars[0]
    mode = camera_state["mode"]
    
    if mode == 0:  
        camera_dist = 80
        camera_height = 50
        cam_x = player["pos"][0] - math.sin(math.radians(player["yaw"])) * camera_dist
        cam_z = player["pos"][2] - math.cos(math.radians(player["yaw"])) * camera_dist
        cam_y = player["pos"][1] + camera_height
        gluLookAt(cam_x, cam_y, cam_z, player["pos"][0], player["pos"][1], player["pos"][2], 0, 1, 0)
    
    elif mode == 1:  
        camera_dist = 150
        camera_height = 100
        cam_x = player["pos"][0] - math.sin(math.radians(player["yaw"])) * camera_dist
        cam_z = player["pos"][2] - math.cos(math.radians(player["yaw"])) * camera_dist
        cam_y = player["pos"][1] + camera_height
        gluLookAt(cam_x, cam_y, cam_z, player["pos"][0], player["pos"][1], player["pos"][2], 0, 1, 0)

    elif mode == 2:  
        gluLookAt(player["pos"][0], player["pos"][1] + 200, player["pos"][2], 
                  player["pos"][0], player["pos"][1], player["pos"][2], 0, 0, -1)
    
    elif mode == 3:  
        camera_state["cinematic_timer"] += 0.005
        angle = camera_state["cinematic_timer"]
        radius = 100
        cam_x = player["pos"][0] + math.cos(angle) * radius
        cam_z = player["pos"][2] + math.sin(angle) * radius
        cam_y = player["pos"][1] + 60 + math.sin(angle * 2) * 20
        gluLookAt(cam_x, cam_y, cam_z, player["pos"][0], player["pos"][1], player["pos"][2], 0, 1, 0)




def display():
    
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    
    setup_camera()
    
    render_track()
    render_decorations()
    render_obstacles()
    render_powerups()
    render_all_cars()
    render_hud()

    glutSwapBuffers()



def update_lap_system():
    
    global prev_player_z

    if race_state["race_over"] or race_state["game_over"]:
        return

    player = cars[0]
    z = player["pos"][2]


    if prev_player_z is None:
        prev_player_z = z

    
    crossed_finish = (prev_player_z < finish_line_z) and (z >= finish_line_z)

    if crossed_finish:
        race_state["lap"] += 1

        if race_state["lap"] > race_state["total_laps"]:
            race_state["race_over"] = True
            return

        
        player["pos"][2] = start_line_z - 10
        player["pos"][0] = 0.0
        player["pos"][1] = 26.0
        player["yaw"] = 0.0

        
        prev_player_z = player["pos"][2]
        return

    
    prev_player_z = z



def update_powerups():
    current_time = time.time()
    player = cars[0]
    
    
    if powerup_state["active"]:
        if current_time >= powerup_state["active"]["end_time"]:
            ptype = powerup_state["active"]["type"]

        
            if ptype == "speed_boost":
                player["max_speed"] = powerup_state["active"].get("prev_max_speed", player["max_speed"])

        
            elif ptype == "time_freeze":
                for i in range(1, len(cars)):
                    cars[i]["speed"] = cars[i]["max_speed"]

        powerup_state["active"] = None

    
    
    for pu in powerups:
        if not pu["active"]:
            continue
        
        dx = player["pos"][0] - pu["pos"][0]
        dy = player["pos"][1] - pu["pos"][1]
        dz = player["pos"][2] - pu["pos"][2]
        dist = math.sqrt(dx*dx + dy*dy + dz*dz)
        
        if dist < 35:
            pu["active"] = False
            pu["respawn_time"] = current_time + 10
            game_stats["powerups_collected"] += 1

            if pu["type"] == "speed_boost":
                prev = player["max_speed"]
                player["max_speed"] = prev * 1.5   
                powerup_state["active"] = {"type": "speed_boost", "end_time": current_time + 5, "prev_max_speed": prev}

            elif pu["type"] == "shield":
                powerup_state["shield_active"] = True
            elif pu["type"] == "nitro":
                player["speed"] = min(player["speed"] + 2.0, 2.0)
            elif pu["type"] == "repair":
                player["hp"] = min(100, player["hp"] + 30)
            elif pu["type"] == "time_freeze":
                for i in range(1, len(cars)):
                    cars[i]["speed"] = cars[i]["speed"] * 0.3
                powerup_state["active"] = {"type": "time_freeze", "end_time": current_time + 3}

def resolve_collisions():
    
    player = cars[0]
    current_time = time.time()
    
    
    if player["pos"][0] < track_x_min + 10 or player["pos"][0] > track_x_max - 10:
        if powerup_state["shield_active"]:
            powerup_state["shield_active"] = False   
        else:
            player["hp"] = max(0, player["hp"] - 5)

    player["speed"] *= 0.5
    player["pos"][0] = max(track_x_min + 10, min(track_x_max - 10, player["pos"][0]))

    
    for obs in obstacles:
        if not obs["active"]:
            continue
        
        dx = player["pos"][0] - obs["pos"][0]
        dz = player["pos"][2] - obs["pos"][2]
        dist = math.sqrt(dx*dx + dz*dz)
        
        if obs["type"] == "cone" and dist < 15:
            player["speed"] *= 0.5
        elif obs["type"] == "barrier" and dist < 25:
            if powerup_state["shield_active"]:
                powerup_state["shield_active"] = False
            else:
                player["hp"] = max(0, player["hp"] - 15)
            player["speed"] *= 0.5
        elif obs["type"] == "oil_slick" and dist < 20:
            player_effects["sliding"] = True
            player_effects["slide_end_time"] = current_time + 2
        elif obs["type"] == "speed_bump" and dist < 20:
            player["pos"][1] += 5
    
    
    for i in range(1, len(cars)):
        other = cars[i]
        dx = player["pos"][0] - other["pos"][0]
        dz = player["pos"][2] - other["pos"][2]
        dist = math.sqrt(dx*dx + dz*dz)
        
        if dist < 35:
            if current_time - _last_hit_time[i] > 0.6:
                game_stats["enemies_hit"] += 1
                _last_hit_time[i] = current_time
            
            if powerup_state["shield_active"]:
                powerup_state["shield_active"] = False
            else:
                player["hp"] = max(0, player["hp"] - 10)
                other["hp"] = max(0, other["hp"] - 10)
            
            player["pos"][2] -= 10
            other["pos"][2] += 10
            player["speed"] *= 0.7
            other["speed"] *= 0.7
    
    
    if player["hp"] <= 0:
        race_state["game_over"] = True
    
    
    if player["pos"][1] > 30:
        player["pos"][1] = max(26, player["pos"][1] - 0.5)


def spawn_firework(screen_w, screen_h):
    
    x = random.uniform(screen_w * 0.2, screen_w * 0.8)
    y = random.uniform(screen_h * 0.05, screen_h * 0.15)

    vx = random.uniform(-20, 20)
    vy = random.uniform(120, 220)

    r = random.random()
    g = random.random()
    b = random.random()

    fireworks.append({
        "x": x, "y": y,
        "vx": vx, "vy": vy,
        "life": random.uniform(1.0, 1.6),
        "r": r, "g": g, "b": b
    })



def update_fireworks():
    global _firework_last_time, _firework_last_spawn

    now = time.time()
    if _firework_last_time == 0.0:
        _firework_last_time = now
    dt = now - _firework_last_time
    _firework_last_time = now

    
    sw, sh = 800, 600

    
    if now - _firework_last_spawn > 0.25:
        for _ in range(10):
            spawn_firework(sw, sh)
        _firework_last_spawn = now


    gravity = 180.0
    alive = []
    for p in fireworks:
        p["life"] -= dt
        if p["life"] <= 0:
            continue
        p["vy"] -= gravity * dt
        p["x"] += p["vx"] * dt
        p["y"] += p["vy"] * dt
        alive.append(p)

    fireworks[:] = alive


def render_fireworks_2d():
    
    glDisable(GL_DEPTH_TEST)

    glBegin(GL_POINTS)
    for p in fireworks:
        glColor3f(p["r"], p["g"], p["b"])
        glVertex2f(p["x"], p["y"])
    glEnd()

    glEnable(GL_DEPTH_TEST)



def update_player_movement():
    player = cars[0]
    current_time = time.time()
    
    
    if player_effects["sliding"]:
        if current_time >= player_effects["slide_end_time"]:
            player_effects["sliding"] = False
        else:
            
            player["yaw"] += random.uniform(-5, 5)
    
    speed = player["max_speed"]
    rad = math.radians(player["yaw"])
    dx = math.sin(rad) * speed
    dz = math.cos(rad) * speed

    if b'w' in keys_pressed and not race_state["game_over"]:
        player["pos"][0] += dx
        player["pos"][2] += dz
        player["speed"] = speed
        player["wheel_rot"] = (player["wheel_rot"] + 20) % 360

    if b's' in keys_pressed and not race_state["game_over"]:
        player["pos"][0] -= dx * 0.5
        player["pos"][2] -= dz * 0.5
        player["speed"] = -speed * 0.5
        player["wheel_rot"] = (player["wheel_rot"] - 20) % 360

    if b'a' in keys_pressed and not player_effects["sliding"]:
        player["yaw"] += 0.3

    if b'd' in keys_pressed and not player_effects["sliding"]:
        player["yaw"] -= 0.3

    margin_x = 8
    if player["pos"][0] < track_x_min + margin_x:
        player["pos"][0] = track_x_min + margin_x
    if player["pos"][0] > track_x_max - margin_x:
        player["pos"][0] = track_x_max - margin_x
        

def update_ai():
    current_time = time.time()
    
    for i in range(1, len(cars)):
        car = cars[i]
        
        
        if powerup_state["active"] and powerup_state["active"]["type"] == "time_freeze":
            if current_time >= powerup_state["active"]["end_time"]:
                car["speed"] = car["max_speed"]
        
        car["pos"][2] += car["speed"]
        car["wheel_rot"] = (car["wheel_rot"] + car["speed"]*5) % 360
        
        if car["pos"][2] > finish_line_z + 50:
            car["pos"][2] = start_line_z
            car["lap"] = car.get("lap", 1) + 1

            
def update_checkpoints():
    if race_state["race_over"] or race_state["game_over"]:
        return

    player_z = cars[0]["pos"][2]
    r = race_mgmt["checkpoint_radius"]

    
    for idx, cp_z in enumerate(race_mgmt["checkpoints_z"]):
        if idx in race_mgmt["passed_checkpoints"]:
            continue
        if abs(player_z - cp_z) <= r:
            race_mgmt["passed_checkpoints"].add(idx)



def update_wrong_way():
    
    if race_state["race_over"] or race_state["game_over"]:
        race_mgmt["wrong_way"] = False
        return

    now = time.time()
    player_z = cars[0]["pos"][2]
    last_z = race_mgmt["last_z"]

    dz = player_z - last_z
    race_mgmt["last_z"] = player_z

    
    if dz < -0.05:
        if not race_mgmt["wrong_way"]:
            race_mgmt["wrong_way"] = True
            race_mgmt["wrong_way_since"] = now
    else:

        race_mgmt["wrong_way"] = False


def update_positions():
    
    track_len = max(1.0, (finish_line_z - start_line_z))

    def car_progress(car, is_player=False):
        lap = race_state["lap"] if is_player else car.get("lap", 1)
        return (lap - 1) * track_len + (car["pos"][2] - start_line_z)

    player_prog = car_progress(cars[0], is_player=True)

    better = 0
    for i in range(1, len(cars)):
        if cars[i]["hp"] <= 0:
            continue
        if car_progress(cars[i]) > player_prog:
            better += 1

    race_mgmt["player_place"] = 1 + better
    
    
    
    
def update_race_timers():
    
    if pause_state["paused"] or race_state["race_over"] or race_state["game_over"]:
        
        race_mgmt["last_update_time"] = time.time()
        return

    now = time.time()
    last = race_mgmt["last_update_time"]
    if last is None:
        race_mgmt["last_update_time"] = now
        return

    dt = now - last
    race_mgmt["last_update_time"] = now

    if dt < 0:
        dt = 0

    race_mgmt["race_elapsed"] += dt
    race_mgmt["lap_elapsed"] += dt




def idle():
    
    
    if pause_state["paused"]:
        glutPostRedisplay()
        return
        
        
    update_race_timers()
    update_distance_covered()
    update_player_movement()
    update_ai()
    update_lap_system()
    update_checkpoints()
    update_wrong_way()
    update_positions()
    update_powerups()
    resolve_collisions()
    
    
        
    if race_state["race_over"] and (race_mgmt["player_place"] == 1) and not race_state["game_over"]:
        update_fireworks()

    glutPostRedisplay()
    


def fmt_mmss_mmm(seconds):
    
    if seconds is None:
        return "--:--.---"
    if seconds < 0:
        seconds = 0
    mm = int(seconds // 60)
    ss = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{mm:02d}:{ss:02d}.{ms:03d}"




    
    
def restart_game():
    global prev_player_z


    keys_pressed.clear()

    
    pause_state["paused"] = False

    
    race_state["lap"] = 1
    race_state["race_over"] = False
    race_state["game_over"] = False
    race_state["player_crossed_finish"] = False
    race_state["player_before_finish"] = True
    
    game_stats["distance"] = 0.0
    game_stats["enemies_hit"] = 0
    game_stats["powerups_collected"] = 0
    global _prev_dist_z
    _prev_dist_z = None
    for i in range(len(_last_hit_time)):
        _last_hit_time[i] = 0.0

    fireworks.clear()
    global _firework_last_time, _firework_last_spawn
    _firework_last_time = 0.0
    _firework_last_spawn = 0.0


    
    init_scene()

    
    cars[0]["pos"][0] = 0.0
    cars[0]["pos"][1] = 26.0
    cars[0]["pos"][2] = start_line_z - 10
    cars[0]["yaw"] = 0.0
    cars[0]["speed"] = 0.0


    prev_player_z = cars[0]["pos"][2]


    now = time.time()
    race_mgmt["race_start_time"] = now
    race_mgmt["lap_start_time"] = now
    race_mgmt["last_z"] = cars[0]["pos"][2]
    race_mgmt["wrong_way"] = False
    race_mgmt["wrong_way_since"] = 0.0
    race_mgmt["passed_checkpoints"] = set()
    race_mgmt["last_lap_time"] = None
    race_mgmt["best_lap_time"] = None
    race_mgmt["player_place"] = 1

    
    for i in range(1, len(cars)):
        cars[i]["lap"] = 1
        cars[i]["pos"][2] = start_line_z - (20 + i * 10)

    
    glutPostRedisplay()

    

def keyboardListener(key, x, y):
    
    if key == b'\x1b':   
        os.exit(0)
    

    
    if key == b'p' or key == b'P':
        pause_state["paused"] = not pause_state["paused"]
        return

    
    if key == b'r' or key == b'R':
        pause_state["paused"] = False
        return

    
    if key == b' ':
        restart_game()
        return

    
    keys_pressed.add(key)

    if key == b'c' or key == b'C':
        camera_state["mode"] = (camera_state["mode"] + 1) % 4




def keyboardListenerUp(key, x, y):
    keys_pressed.discard(key)


def main():
    glutInit(sys.argv)
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGB | GLUT_DEPTH)
    glutInitWindowSize(800, 600)
    glutCreateWindow(b"Velocity Dash 3D - Racing Game")

    
    glViewport(0, 0, 800, 600)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(60.0, 800 / 600, 0.1, 1000.0)
    glMatrixMode(GL_MODELVIEW)

    init_scene()

    glutDisplayFunc(display)
    glutIdleFunc(idle)
    glutKeyboardFunc(keyboardListener)
    glutKeyboardUpFunc(keyboardListenerUp)

    glutMainLoop()


if __name__ == "__main__":
    main()