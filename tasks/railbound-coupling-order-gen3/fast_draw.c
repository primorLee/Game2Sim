/* The search of env/layout.py once more, only faster. It finds the numbers in env/draws.json, and nothing else uses it: env/layout.py draws the same
   puzzle again from such a number, and tests/test_luck.py compares the two.   cc -O2 -shared -fPIC -o fast_draw.so fast_draw.c   See fast_draw.py. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

enum { COLUMNS = 5, ROWS = 4, CELLS = 20, MOST = 12, LIMIT = 60000, FEATURES = 26, ROOM = 200000 };
#define GAP 0.90
#define CAR_LONG (2 * 0.027 / 0.080)
#define CURVE 0.78539816339744830962 /* pi / 4 */
#ifndef LUCK
#define LUCK 0.08
#endif
#ifndef FEW
#define FEW 20   /* a board with fewer layouts than this is no good */
#endif
typedef struct { int8_t out, one, two; } Flow;                  /* -1: none */
typedef struct { int pieces; double way[3]; Flow flow[CELLS]; int8_t count[4]; } Layout;
typedef struct { int kind, a, b, c, second, sign; } Habit;      /* kind 0: any, 1 or -1: least or most of feature a, 2: the sum a, b, c of the ways */

static uint64_t state;
static uint64_t mix(uint64_t z) { z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL; z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL; return z ^ (z >> 31); }
static int below(int n) { state += 0x9E3779B97F4A7C15ULL; return (int)(mix(state) % (uint64_t)n); }

static Layout *found; static int many;
static Flow flow[CELLS]; static int8_t owner[CELLS]; static double run_out[CELLS], total[3];
static int next_[CELLS][4], far_[CELLS], door, steps, start_cell[3], start_heading[3];

static int step_to(int cell, int h) {
    int c = cell % COLUMNS + (h == 0) - (h == 2), r = cell / COLUMNS + (h == 1) - (h == 3);
    return c < 0 || c >= COLUMNS || r < 0 || r >= ROWS ? -1 : r * COLUMNS + c;
}
static int begin(int i, int left);
static int enter(int i, int k, int h, int left, double run) {   /* 0: it takes too long */
    if (++steps > LIMIT) return 0;
    if (k < 0) return 1;
    Flow here = flow[k];
    if (here.out >= 0) {
        int who = owner[k];
        if (who != i && here.two < 0 && ((here.out != here.one && here.out == h) || (here.out == here.one && ((h - here.out) & 1)))) {
            flow[k].two = (int8_t)h;
            total[i] = run + (h == here.out ? 1.0 : CURVE) + total[who] - run_out[k];
            if (!begin(i + 1, left)) return 0;
            flow[k] = here;
        }
        return 1;
    }
    if (left < (i ? 1 : far_[k]) || far_[k] == 99) return 1;
    owner[k] = (int8_t)i;
    int turns[3] = {h, (h + 1) % 4, (h + 3) % 4};
    for (int t = 0; t < 3; t++) {
        int out = turns[t];
        double length = run + (out == h ? 1.0 : CURVE);
        flow[k] = (Flow){(int8_t)out, (int8_t)h, -1};
        run_out[k] = length;
        if (k == door && out == 0) { total[i] = length; if (!begin(i + 1, left - 1)) return 0; }
        else if (!enter(i, next_[k][out], out, left - 1, length)) return 0;
    }
    flow[k] = (Flow){-1, -1, -1};
    owner[k] = -1;
    return 1;
}
static int begin(int i, int left) {
    if (i < 3) return enter(i, next_[start_cell[i]][start_heading[i]], start_heading[i], left, 0.5);
    if (many == ROOM) return 0;
    Layout *l = &found[many++];
    l->pieces = MOST - left;
    memcpy(l->way, total, sizeof total); memcpy(l->flow, flow, sizeof flow); memset(l->count, 0, 4);
    for (int k = 0; k < CELLS; k++) {
        Flow f = flow[k];
        if (f.out < 0) continue;
        if (f.two < 0) l->count[f.out != f.one]++;
        else l->count[(((f.one == f.out ? f.two : f.one) - f.out) & 3) == 3 ? 2 : 3]++;
    }
    return 1;
}

static int order_is(const double *w, const int *n, double gap) { return w[n[1]] - w[n[0]] >= gap && w[n[2]] - w[n[1]] >= gap; }
static void sorted(const double *w, int *s) {                   /* stable, as in Python */
    s[0] = 0; s[1] = 1; s[2] = 2;
    for (int i = 1; i < 3; i++) for (int j = i; j > 0 && w[s[j]] < w[s[j - 1]]; j--) { int x = s[j]; s[j] = s[j - 1]; s[j - 1] = x; }
}
static void look(const Layout *l, const int *n, float *f) {
    f[0] = l->pieces;
    for (int k = 0; k < 3; k++) f[1 + k] = l->way[n[k]];
    for (int k = 0; k < 4; k++) f[4 + k] = l->count[k];
    uint32_t path[3];
    for (int k = 0; k < 3; k++) {
        int h = start_heading[n[k]], cell = next_[start_cell[n[k]]][h], curves = 0, straights = 0, side = 0; path[k] = 0;
        for (;;) {
            path[k] |= 1u << cell;
            Flow here = l->flow[cell];
            if (here.out == h) straights++; else { curves++; side += here.two >= 0; }
            h = here.out;
            if (cell == door && h == 0) break;
            cell = next_[cell][h];
        }
        f[8 + 3 * k] = curves; f[9 + 3 * k] = straights; f[10 + 3 * k] = side;
    }
    uint32_t a = path[0], b = path[1], c = path[2];
#define C(x) __builtin_popcount(x)
    f[17] = C(a & b); f[18] = C(a & c); f[19] = C(b & c); f[20] = C(a & ~b & ~c); f[21] = C(b & ~a & ~c); f[22] = C(c & ~a & ~b);
    int s[3]; const double w[3] = {l->way[n[0]], l->way[n[1]], l->way[n[2]]}; sorted(w, s);
    double x = w[s[1]] - w[s[0]], y = w[s[2]] - w[s[1]];
    f[23] = w[s[2]] - w[s[0]]; f[24] = w[0] + w[1] + w[2]; f[25] = x < y ? x : y;
}
static float value(const Habit *h, const float *f) {
    return h->kind == 0 ? 0 : h->kind == 2 ? h->a * f[1] + h->b * f[2] + h->c * f[3] : h->kind * f[h->a];
}
static double chance(const Habit *h, const float (*seen)[FEATURES], const uint8_t *right, int n) {
    float low = 1e9f, low2 = 1e9f; int hit = 0, all = 0;
    for (int i = 0; i < n; i++) { float v = value(h, seen[i]); if (v < low) low = v; }
    for (int i = 0; i < n; i++) if (value(h, seen[i]) <= low + 1e-4f) { float v = h->sign ? h->sign * seen[i][h->second] : 0; if (v < low2) low2 = v; }
    for (int i = 0; i < n; i++) if (value(h, seen[i]) <= low + 1e-4f && (h->sign ? h->sign * seen[i][h->second] : 0) <= low2 + 1e-4f) { all++; hit += right[i]; }
    return (double)hit / all;
}

static float (*seen)[FEATURES]; static uint8_t *right_; static int *able, mine;
/* One draw. 1 if it is good: then seen, right_ and mine hold its layouts. */
static int draw(uint64_t seed, uint64_t number, int version, const int *wrong, const Habit *drop, int drops) {
    state = mix(mix((uint64_t)version * 1000003u + seed) + number);
    int exit_row = below(ROWS), cells[CELLS], n = 0, blocked[CELLS] = {0}, first[3];
    for (int k = 0; k < CELLS; k++) if (k != exit_row * COLUMNS + COLUMNS - 1) cells[n++] = k;
    int take = 3 + (below(3) == 2 ? 2 : 1);
    for (int i = 0; i < take; i++) { int j = i + below(n - i), x = cells[i]; cells[i] = cells[j]; cells[j] = x; blocked[cells[i]] = 1; }
    for (int i = 0; i < 3; i++) start_cell[i] = cells[i];
    for (int i = 0; i < 3; i++) start_heading[i] = below(4);
    for (int i = 0; i < 3; i++) { first[i] = next_[start_cell[i]][start_heading[i]]; if (first[i] < 0 || blocked[first[i]]) return 0; for (int j = 0; j < i; j++) if (first[i] == first[j]) return 0; }
    door = exit_row * COLUMNS + COLUMNS - 1;
    int line[CELLS], a = 0, b = 0;
    for (int k = 0; k < CELLS; k++) far_[k] = 99;
    far_[door] = 1; line[b++] = door;
    while (a < b) { int c = line[a++]; for (int h = 0; h < 4; h++) { int to = next_[c][h]; if (to >= 0 && !blocked[to] && far_[to] == 99) { far_[to] = far_[c] + 1; line[b++] = to; } } }
    for (int i = 0; i < 3; i++) if (far_[first[i]] > MOST - 2) return 0;
    for (int k = 0; k < CELLS; k++) { flow[k] = (Flow){-1, -1, -1}; owner[k] = -1; }
    many = steps = 0;
    if (!begin(0, MOST) || many < FEW) return 0;
    int stocks[28][4], s = 0;
    for (int x = 3; x < 10; x++) for (int l = 1; l < 3; l++) for (int r = 1; r < 3; r++) { int t[4] = {x, 16 - x - l - r, l, r}; memcpy(stocks[s++], t, sizeof t); }
    for (int q = 0; q < 28; q++) {
        int j = q + below(28 - q), t[4]; memcpy(t, stocks[q], sizeof t); memcpy(stocks[q], stocks[j], sizeof t); memcpy(stocks[j], t, sizeof t);
        const int *stock = stocks[q];
        int fewest = 99, fine = 1, ok = 0, smallest = 99, order[3], numbers[3], some = 0;
        mine = 0;
        for (int i = 0; i < many; i++) {
            const Layout *l = &found[i];
            if (l->count[0] <= stock[0] && l->count[1] <= stock[1] && l->count[2] <= stock[2] && l->count[3] <= stock[3]) { able[mine++] = i; if (l->pieces < fewest) fewest = l->pieces; }
        }
        if (mine < FEW) continue;
        for (int i = 0; i < mine && fine; i++) {
            const Layout *l = &found[able[i]];
            if (l->pieces > fewest) continue;
            if (!some++) sorted(l->way, order);
            fine = order_is(l->way, order, GAP);
        }
        if (!fine) continue;
        for (int i = 0; i < 3; i++) numbers[wrong[i]] = order[i];
        for (int i = 0; i < mine; i++) {
            const Layout *l = &found[able[i]];
            ok += right_[i] = order_is(l->way, numbers, CAR_LONG);
            if (l->pieces < smallest && order_is(l->way, numbers, GAP)) smallest = l->pieces;
        }
        if (!ok || (double)ok / mine > LUCK || smallest == 99 || smallest < fewest + 2 || smallest < 9) continue;
        for (int i = 0; i < mine; i++) look(&found[able[i]], numbers, seen[i]);
        for (int d = 0; d < drops && fine; d++) fine = chance(&drop[d], (const float (*)[FEATURES])seen, right_, mine) == 0;
        if (fine) return 1;
    }
    return 0;
}
static void ready(void) {
    if (found) return;
    found = malloc(ROOM * sizeof *found); seen = malloc(ROOM * sizeof *seen); right_ = malloc(ROOM); able = malloc(ROOM * sizeof *able);
    for (int k = 0; k < CELLS; k++) for (int h = 0; h < 4; h++) next_[k][h] = step_to(k, h);
}
/* The number of the first good draw from `begin_` on, or -1 if none of the next `most` is good. */
int64_t first_good(uint64_t seed, int64_t begin_, int64_t most, int version, const int *wrong, const Habit *drop, int drops) {
    ready();
    for (int64_t k = begin_; k < begin_ + most; k++) if (draw(seed, (uint64_t)k, version, wrong, drop, drops)) return k;
    return -1;
}
/* The chance of every habit on the board that first_good found last, in parts of 255. */
void chances(const Habit *habits, int n, uint8_t *out) { for (int i = 0; i < n; i++) out[i] = (uint8_t)lround(255 * chance(&habits[i], (const float (*)[FEATURES])seen, right_, mine)); }
