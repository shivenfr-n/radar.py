import pygame
import math
import requests
import time
import os

WIDTH, HEIGHT = 1000, 1000
CENTER_X, CENTER_Y = WIDTH // 2, HEIGHT // 2
RADIUS = 450

LAT = 51.47
LON = -0.45

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Flight Radar")

clock = pygame.time.Clock()

font = pygame.font.SysFont("Arial", 20)
small_font = pygame.font.SysFont("Arial", 16)

zoom = 1.0
offset_x = 0
offset_y = 0

dragging = False
last_mouse_x = 0
last_mouse_y = 0

sweep_angle = 0
planes = []
selected_plane = None

search_text = ""
search_active = False

aircraft_image = None
if os.path.exists("a320.png"):
    try:
        aircraft_image = pygame.image.load("a320.png").convert_alpha()
    except Exception as e:
        print("Image load error:", e)

def get_planes():
    try:
        url = "https://opensky-network.org/api/states/all?lamin=50&lomin=-2&lamax=53&lomax=2"
        response = requests.get(url, timeout=10)

        if response.status_code != 200:
            return []

        data = response.json()
        result = []

        if not data.get("states"):
            return result

        for state in data["states"]:
            lat = state[6]
            lon = state[5]

            if lat is None or lon is None:
                continue

            result.append({
                "callsign": state[1].strip() if state[1] else "UNKNOWN",
                "lat": lat,
                "lon": lon,
                "altitude": state[7] or 0,
                "velocity": state[9] or 0,
                "heading": state[10] or 0
            })

        return result

    except Exception as e:
        print("OpenSky error:", e)
        return []

def update_plane_positions():
    radar_x = CENTER_X + offset_x
    radar_y = CENTER_Y + offset_y

    for plane in planes:
        dx = (plane["lon"] - LON) * 150 * zoom
        dy = (plane["lat"] - LAT) * -150 * zoom

        plane["x"] = int(radar_x + dx)
        plane["y"] = int(radar_y + dy)

last_update = 0
running = True

while running:

    now = time.time()

    if now - last_update > 10:
        planes = get_planes()
        update_plane_positions()
        last_update = now

    search_rect = pygame.Rect(20, 80, 260, 35)

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN and search_active:

            if event.key == pygame.K_BACKSPACE:
                search_text = search_text[:-1]

            elif event.key == pygame.K_RETURN:

                for plane in planes:

                    if search_text.upper() in plane["callsign"].upper():

                        selected_plane = plane

                        offset_x += CENTER_X - plane["x"]
                        offset_y += CENTER_Y - plane["y"]

                        update_plane_positions()
                        break

            else:
                if event.unicode.isprintable():
                    search_text += event.unicode

        if event.type == pygame.MOUSEWHEEL:

            if event.y > 0:
                zoom *= 1.1
            else:
                zoom /= 1.1

            zoom = max(0.3, min(zoom, 8.0))
            update_plane_positions()

        if event.type == pygame.MOUSEBUTTONDOWN:

            if search_rect.collidepoint(event.pos):
                search_active = True
            else:
                search_active = False

            if event.button == 1:

                dragging = True
                last_mouse_x, last_mouse_y = pygame.mouse.get_pos()

                mx, my = pygame.mouse.get_pos()

                selected_plane = None

                for plane in planes:

                    if "x" not in plane:
                        continue

                    dist = math.hypot(mx - plane["x"], my - plane["y"])

                    if dist < 10:
                        selected_plane = plane
                        dragging = False
                        break

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            dragging = False

        if event.type == pygame.MOUSEMOTION and dragging:

            mx, my = pygame.mouse.get_pos()

            offset_x += mx - last_mouse_x
            offset_y += my - last_mouse_y

            last_mouse_x = mx
            last_mouse_y = my

            update_plane_positions()

    screen.fill((0, 15, 0))

    radar_x = CENTER_X + offset_x
    radar_y = CENTER_Y + offset_y

    for r in range(50, 500, 50):
        pygame.draw.circle(screen, (0, 100, 0), (radar_x, radar_y), int(r * zoom), 1)

    for a in range(0, 360, 30):
        x = radar_x + math.cos(math.radians(a)) * (RADIUS * zoom)
        y = radar_y + math.sin(math.radians(a)) * (RADIUS * zoom)

        pygame.draw.line(screen, (0, 70, 0), (radar_x, radar_y), (x, y), 1)

    sweep_angle = (sweep_angle + 1) % 360

    for i in range(25):

        angle = sweep_angle - i * 2
        brightness = max(10, 255 - i * 10)

        end_x = radar_x + math.cos(math.radians(angle - 90)) * (RADIUS * zoom)
        end_y = radar_y + math.sin(math.radians(angle - 90)) * (RADIUS * zoom)

        pygame.draw.line(
            screen,
            (0, brightness, 0),
            (radar_x, radar_y),
            (end_x, end_y),
            2
        )

    pygame.draw.circle(screen, (0, 255, 0), (radar_x, radar_y), 5)

    for plane in planes:

        if "x" not in plane:
            continue

        px, py = plane["x"], plane["y"]

        color = (255, 255, 0) if plane == selected_plane else (120, 255, 120)

        pygame.draw.circle(screen, color, (px, py), 5)

        heading = math.radians(plane["heading"])

        hx = px + math.sin(heading) * 15
        hy = py - math.cos(heading) * 15

        pygame.draw.line(screen, (255, 255, 255), (px, py), (hx, hy), 2)

        label = small_font.render(plane["callsign"], True, (180, 255, 180))
        screen.blit(label, (px + 8, py - 8))

    screen.blit(font.render(f"Zoom: {zoom:.1f}x", True, (0, 255, 0)), (20, 20))
    screen.blit(font.render(f"Aircraft: {len(planes)}", True, (0, 255, 0)), (20, 50))

    pygame.draw.rect(screen, (20, 20, 20), search_rect)
    pygame.draw.rect(screen, (0, 255, 0), search_rect, 2)

    search_surface = font.render(search_text, True, (0, 255, 0))
    screen.blit(search_surface, (25, 87))

    if selected_plane:

        panel = pygame.Rect(WIDTH - 340, 40, 300, 340)

        pygame.draw.rect(screen, (15, 15, 25), panel)
        pygame.draw.rect(screen, (255, 255, 255), panel, 1)

        if aircraft_image:
            img = pygame.transform.smoothscale(aircraft_image, (260, 120))
            screen.blit(img, (WIDTH - 320, 55))

        lines = [
            selected_plane["callsign"],
            "",
            f"Altitude : {int(selected_plane['altitude'])} m",
            f"Speed    : {int(selected_plane['velocity'])} m/s",
            f"Heading  : {int(selected_plane['heading'])}°",
            f"Latitude : {selected_plane['lat']:.4f}",
            f"Longitude: {selected_plane['lon']:.4f}"
        ]

        for i, text in enumerate(lines):
            txt = font.render(str(text), True, (255, 255, 255))
            screen.blit(txt, (WIDTH - 320, 200 + i * 28))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
