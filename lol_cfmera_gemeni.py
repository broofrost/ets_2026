import cv2
import numpy as np
import serial
import time

# --- НАСТРОЙКИ ---
CAMERA_ID = 0
SERIAL_PORT = "COM3"  # Для Linux/Mac: "/dev/ttyACM0"
BAUDRATE = 115200
USE_SERIAL = False    # Поставьте True, когда подключите RP2040

# --- ГЕОМЕТРИЯ ПОЛЯ (мм) ---
PITCH = 28
HALF_CELL = PITCH / 2
ROWS = "АБВГДЕ"
COLS = 9
BUF_X = PITCH * COLS

MARKERS_MM = {27: (0, 0), 28: (224, 0), 29: (252, 168)}
CORNER_OFFSETS = 9 * np.float32([(-1, 1), (1, 1), (1, -1), (-1, -1)])
MARKER_CORNERS_MM = np.float32(list(MARKERS_MM.values()))[:, None, :] + CORNER_OFFSETS

CELLS = [(f"{r}{c}", (PITCH * c, PITCH * k)) for k, r in enumerate(ROWS, 1) for c in range(COLS)]
BUFFER = [(f"{r}9", (BUF_X, PITCH * k)) for k, r in enumerate(ROWS[:-1], 1)]
POSITIONS = CELLS + BUFFER
POS_MM = np.float32([p for _, p in POSITIONS])
BOARD_EXTENT = np.float32([(-14, -9), (BUF_X + 9, -9), (BUF_X + 9, 182), (-14, 182)])

# --- ПАРАМЕТРЫ КОМПЬЮТЕРНОГО ЗРЕНИЯ ---
PPM = 3
CPPM = 2
SCALE = CPPM / PPM
TOP_SIZE = (288 * PPM, 204 * PPM)
FIELD_TO_TOP = np.float64([[PPM, 0, 20 * PPM], [0, -PPM, 190 * PPM], [0, 0, 1]])
COLOR_TO_FIELD = np.linalg.inv(FIELD_TO_TOP) @ np.diag([1 / SCALE, 1 / SCALE, 1])

# Название (латиницей для OpenCV), диапазоны H, мин. насыщенность S, цвет обводки BGR
COLORS = (
    ("RED", ((0, 11), (170, 179)), 85, (50, 60, 250)),
    ("YEL", ((17, 39),), 70, (0, 220, 250)),
    ("GRN", ((40, 89),), 70, (55, 215, 70)),
    ("BLU", ((90, 119),), 75, (245, 155, 30)),
    ("PRP", ((120, 150),), 43, (245, 100, 195)),
    ("PNK", ((151, 169),), 65, (190, 95, 245)),
)
KERNEL = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))

# Транслитерация русских букв клеток для корректной отрисовки в cv2.putText
RUS_TO_ENG = str.maketrans("АБВГДЕ", "ABVGDE")


def project(pts, mat):
    return cv2.perspectiveTransform(pts.reshape(1, -1, 2), mat).reshape(pts.shape)


def get_homography(markers, gray):
    obs = np.stack([markers[i].reshape(4, 2) for i in MARKERS_MM])
    img_pts, fld_pts = obs.reshape(-1, 2), MARKER_CORNERS_MM.reshape(-1, 2)
    mat, _ = cv2.findHomography(fld_pts, img_pts, 0)
    if mat is None or not np.isfinite(mat).all():
        return None

    depth = BOARD_EXTENT @ mat[2, :2] + mat[2, 2]
    if not (np.all(depth > 0) or np.all(depth < 0)):
        return None

    err = np.linalg.norm(project(fld_pts, mat) - img_pts, axis=1).max()
    edges = np.linalg.norm(obs - np.roll(obs, 1, axis=1), axis=2)
    if err > max(2.5, 0.22 * np.median(edges)):
        return None

    img_to_top = FIELD_TO_TOP @ np.linalg.inv(mat)
    gray_top = cv2.warpPerspective(gray, img_to_top, TOP_SIZE, borderValue=255)
    exp_top = project(POS_MM[:len(CELLS)], FIELD_TO_TOP)
    
    rad = 11 * PPM
    nom_area = np.pi * (3 * PPM) ** 2
    f_pts, i_pts = [], []

    for f_pt, t_pt in zip(POS_MM, exp_top):
        x, y = np.rint(t_pt).astype(int)
        tile = gray_top[y - rad:y + rad + 1, x - rad:x + rad + 1]
        if tile.size == 0:
            continue
        _, mask = cv2.threshold(tile, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        best_dot, best_score = None, float("inf")
        for c in cnts:
            area = cv2.contourArea(c)
            bx, by, bw, bh = cv2.boundingRect(c)
            if not (0.4 * nom_area <= area <= 1.75 * nom_area) or min(bw, bh) < 0.7 * max(bw, bh):
                continue
            if bx == 0 or by == 0 or bx + bw == tile.shape[1] or by + bh == tile.shape[0]:
                continue
            if 4 * np.pi * area < 0.63 * cv2.arcLength(c, True) ** 2:
                continue
            m = cv2.moments(c)
            dx, dy = m["m10"] / m["m00"] - rad, m["m01"] / m["m00"] - rad
            dist = np.hypot(dx, dy)
            cx, cy = int(round(dx + rad)), int(round(dy + rad))
            if dist <= 8 * PPM and np.median(tile) - np.median(tile[cy - 2:cy + 3, cx - 2:cx + 3]) >= 23:
                score = dist + abs(area / nom_area - 1) * PPM
                if score < best_score:
                    best_score, best_dot = score, (x + dx, y + dy)
        if best_dot:
            f_pts.append(f_pt)
            i_pts.append(best_dot)

    if len(f_pts) >= 8:
        corr, inliers = cv2.findHomography(np.float32(f_pts), np.float32(i_pts), cv2.RANSAC, 1.7 * PPM)
        if corr is not None:
            supp = np.float32(f_pts)[inliers.ravel().astype(bool)]
            if len(supp) >= 8 and cv2.contourArea(cv2.convexHull(supp)) >= 9 * PITCH ** 2:
                return np.linalg.solve(img_to_top, corr)
    return mat


def find_and_draw_checkers(top_frame):
    small = cv2.resize(top_frame, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    results = []

    for color, ranges, min_s, bgr in COLORS:
        mask = np.zeros(hsv.shape[:2], dtype=np.uint8)
        for lo, hi in ranges:
            mask |= cv2.inRange(hsv, (lo, min_s, 35), (hi, 255, 255))
        mask = cv2.morphologyEx(cv2.morphologyEx(mask, cv2.MORPH_OPEN, KERNEL), cv2.MORPH_CLOSE, KERNEL)
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        for c in cnts:
            area_mm = cv2.contourArea(c) / CPPM ** 2
            if area_mm < 110:
                continue

            center, rad = cv2.minEnclosingCircle(c)
            bx, by, bw, bh = cv2.boundingRect(c)
            pieces = []

            if 9 <= rad / CPPM <= 19 and min(bw, bh) >= 0.63 * max(bw, bh):
                pieces = [(center, rad)]
            elif area_mm >= 1.5 * np.pi * 13 ** 2:
                filled = np.zeros((bh + 2, bw + 2), dtype=np.uint8)
                cv2.drawContours(filled, [c], -1, 255, cv2.FILLED, offset=(1 - bx, 1 - by))
                dist = cv2.distanceTransform(filled, cv2.DIST_L2, 5)
                cnt, _, stats, ctrs = cv2.connectedComponentsWithStats(np.uint8(dist >= 9 * CPPM))
                for i in range(1, cnt):
                    lx, ly = np.rint(ctrs[i]).astype(int)
                    r = round(float(dist[ly, lx]))
                    if stats[i, cv2.CC_STAT_AREA] >= 7 and 9 <= r / CPPM <= 19:
                        pieces.append(((bx + lx - 1, by + ly - 1), r))
                if len(pieces) < 2:
                    pieces = []

            for pt, r_small in pieces:
                x, y = project(np.float32([pt]), COLOR_TO_FIELD)[0]
                if (-14 <= y < 182) and ((-14 <= x < BUF_X - 14) or (BUF_X - 14 <= x < BUF_X + 14 and y < 154)):
                    dists = np.linalg.norm(POS_MM - (x, y), axis=1)
                    idx = int(np.argmin(dists))
                    valid = np.all(np.abs((x, y) - POS_MM[idx]) <= HALF_CELL) if idx >= len(CELLS) else dists[idx] <= 10
                    cell = POSITIONS[idx][0] if valid else "OFF"
                    results.append((color, cell, round(float(x), 1), round(float(y), 1)))

                    # Отрисовка прямо на выпрямленном кадре (переводим координаты обратно в масштаб TOP_SIZE)
                    cx, cy = int(round(pt[0] / SCALE)), int(round(pt[1] / SCALE))
                    cr = int(round(r_small / SCALE))
                    cv2.circle(top_frame, (cx, cy), cr, (0, 0, 0), 4, cv2.LINE_AA)
                    cv2.circle(top_frame, (cx, cy), cr, bgr, 2, cv2.LINE_AA)
                    cv2.circle(top_frame, (cx, cy), 3, (255, 255, 255), -1)
                    
                    label = f"{cell.translate(RUS_TO_ENG)} {color}"
                    cv2.putText(top_frame, label, (cx - 25, cy - cr - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 3)
                    cv2.putText(top_frame, label, (cx - 25, cy - cr - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, bgr, 1)

    return results


# --- ЗАПУСК И ОСНОВНОЙ ЦИКЛ ---
ser = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=1) if USE_SERIAL else None
if ser:
    time.sleep(2)

cap = cv2.VideoCapture(CAMERA_ID, cv2.CAP_DSHOW)
detector = cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50))
last_state = None

print("Запущено. Нажмите 'P' для ручной отправки в RP2040, 'Q' или 'Esc' для выхода.")

while True:
    ok, frame = cap.read()
    if not ok:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    corners, ids, _ = detector.detectMarkers(gray)
    markers = {i: c for i, c in zip([] if ids is None else ids.ravel(), corners) if i in MARKERS_MM}

    checkers = []
    display_frame = frame
    status_text = f"Markers: {len(markers)}/3"
    status_color = (0, 165, 255)

    if len(markers) == 3:
        mat = get_homography(markers, gray)
        if mat is not None:
            display_frame = cv2.warpPerspective(frame, FIELD_TO_TOP @ np.linalg.inv(mat), TOP_SIZE)
            checkers = find_and_draw_checkers(display_frame)
            status_text = f"OK | Checkers found: {len(checkers)}"
            status_color = (0, 255, 0) if checkers else (0, 220, 250)

    # Печатаем в консоль, только если состав или позиции шашек изменились
    current_state = sorted([(c[0], c[1]) for c in checkers])
    if current_state != last_state:
        last_state = current_state
        print(f"Считано шашек ({len(checkers)}):", checkers if checkers else "пусто")

    cv2.putText(display_frame, status_text, (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4)
    cv2.putText(display_frame, status_text, (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
    cv2.imshow("ETZ Vision", display_frame)

    key = cv2.waitKey(1) & 0xFF
    if key in (27, ord("q")):
        break
    if key == ord("p") and ser and checkers:
        # Пример отправки первой найденной шашки
        color, cell, x, y = checkers[0]
        ser.write(f"{cell},{x},{y}\n".encode("utf-8"))
        print(f"--> Отправлено на RP2040: {cell},{x},{y}")

cap.release()
if ser:
    ser.close()
cv2.destroyAllWindows()
