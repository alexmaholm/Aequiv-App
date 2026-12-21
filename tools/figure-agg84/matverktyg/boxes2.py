"""ffmpeg drawbox filter for lettered boxes (no drawtext here): python3 boxes.py "<panel_w>" "A x0 y0 x1 y1 color" ... -> filter text
Each box is drawn in every panel of a row; letters are built from blocks."""
import sys

FONT = {"A": [(0, 1, 1, 6), (4, 1, 1, 6), (1, 0, 3, 1), (1, 3, 3, 1)],
        "B": [(0, 0, 1, 7), (1, 0, 3, 1), (1, 3, 3, 1), (1, 6, 3, 1), (4, 1, 1, 2), (4, 4, 1, 2)],
        "C": [(0, 1, 1, 5), (1, 0, 4, 1), (1, 6, 4, 1)],
        "D": [(0, 0, 1, 7), (1, 0, 3, 1), (1, 6, 3, 1), (4, 1, 1, 5)]}
U = 5


def boxes(panel_w, panels, specs, y_off):
    out = []
    for p in range(panels):
        for letter, x0, y0, x1, y1, col in specs:
            X0, Y0 = x0 + p * panel_w, y0 + y_off
            out.append(f"drawbox=x={X0}:y={Y0}:w={x1 - x0}:h={y1 - y0}:color={col}:t=4")
            out.append(f"drawbox=x={X0 + 6}:y={Y0 + 6}:w={5 * U + 8}:h={7 * U + 8}:color=black@0.75:t=fill")
            for bx, by, bw, bh in FONT[letter]:
                out.append(f"drawbox=x={X0 + 10 + bx * U}:y={Y0 + 10 + by * U}:w={bw * U}:h={bh * U}:color={col}:t=fill")
    return ",".join(out)


if __name__ == "__main__":
    assert FONT.keys() >= {"A", "B", "C", "D"}
    panel_w, panels, y_off = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    specs = []
    for s in sys.argv[4:]:
        letter, x0, y0, x1, y1, col = s.split()
        specs.append((letter, int(x0), int(y0), int(x1), int(y1), col))
    print(boxes(panel_w, panels, specs, y_off))
