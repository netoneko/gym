// A finite-patience worker on a task with a good or a bad route: persist, pivot or stop (docs/horizon.md).
// g++ -O2 -std=c++17 -o horizon horizon.cpp && ./horizon test && ./horizon table && ./horizon sweep
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
struct Params { double good = .60, bad = .12, prior = .45, margin = .02, give_up = .02; int pivot_cost = 1; double loss = 0; };
struct Rng { uint32_t s = 137; double next() { s = 1664525u*s + 1013904223u; return s/4294967296.0; } };
enum Policy { PERSIST, ADAPT, OPTIMAL };
constexpr int R = 121, K = 25;
struct Tail {   // B(r,k,p) = Pr(Binomial(r,p) >= k)
    std::vector<double> v;
    explicit Tail(double p) : v(R*K) { for (int r = 0; r < R; r++) for (int k = 0; k < K; k++) v[r*K + k] = k == 0 ? 1 : r == 0 ? 0 : p*v[(r - 1)*K + k - 1] + (1 - p)*v[(r - 1)*K + k]; }
    double operator()(int r, int k) const { return r < 0 ? 0 : v[r*K + std::max(k, 0)]; }
};
double posterior(double q, bool ok, const Params & p) { const double o = q/(1 - q)*(ok ? p.good/p.bad : (1 - p.good)/(1 - p.bad)); return o/(1 + o); }
// The best chance of success there is: value of (minutes left, units left, belief), the belief being the route's successes and failures so far.
// No progress loss and a pivot of one minute. choice() is true where pivoting is strictly better.
struct Optimal {
    static constexpr int F = R; std::vector<float> v; std::vector<char> pivot; int H, N;
    size_t at(int r, int k, int s, int f) const { return ((size_t(r)*(N + 1) + k)*(N + 1) + s)*(H + 1) + f; }
    Optimal(int H, int N, const Params & p) : v(size_t(H + 1)*(N + 1)*(N + 1)*(H + 1)), pivot(v.size()), H(H), N(N) {
        std::vector<double> belief((N + 1)*(H + 1));
        for (int s = 0; s <= N; s++) for (int f = 0; f <= H; f++) { const double a = p.prior*pow(p.good, s)*pow(1 - p.good, f), b = (1 - p.prior)*pow(p.bad, s)*pow(1 - p.bad, f); belief[s*(H + 1) + f] = a/(a + b); }
        for (int r = 0; r <= H; r++) for (int k = 0; k <= N; k++) for (int s = 0; s + k <= N; s++) for (int f = 0; f + r <= H; f++) {
            float & x = v[at(r, k, s, f)];
            if (k == 0) { x = 1; continue; }
            if (r == 0) { x = 0; continue; }
            const double q = belief[s*(H + 1) + f], w = q*p.good + (1 - q)*p.bad;
            const double stay = w*v[at(r - 1, k - 1, s + 1, f)] + (1 - w)*v[at(r - 1, k, s, f + 1)], move = v[at(r - 1, k, 0, 0)];
            x = std::max(stay, move); pivot[at(r, k, s, f)] = move > stay + 1e-7;
        }
    }
};
struct Out { double success = 0, partial = 0, minutes = 0, to_success = 0, tension = 0, active = 0, pivots = 0, stopped = 0; std::vector<double> at, alive; };
Out run(int N, int H, Policy pol, const Params & p, Rng & g, int trials) {
    static Params last; static Tail A(.60), B(.12);
    if (memcmp(&last, &p, sizeof p)) { A = Tail(p.good); B = Tail(p.bad); last = p; }
    const Optimal * best = pol == OPTIMAL ? new Optimal(H, N, p) : nullptr;
    Out o; o.at.assign(H + 1, 0); o.alive.assign(H + 1, 0);
    for (int t = 0; t < trials; t++) {
        bool good = g.next() < p.prior; double q = p.prior; int left = N, r = H, s = 0, f = 0, pivots = 0;
        while (left > 0 && r > 0) {
            bool move = false;
            if (pol == ADAPT) {
                const double stay = q*A(r, left) + (1 - q)*B(r, left), again = std::min(N, left + int(std::lround(p.loss*(N - left))));
                const double go = p.prior*A(r - p.pivot_cost, again) + (1 - p.prior)*B(r - p.pivot_cost, again);
                if (stay < p.give_up && go < p.give_up) { o.stopped++; break; }
                move = go > stay + p.margin;
            } else if (pol == OPTIMAL) move = best->pivot[best->at(r, left, s, f)];
            const int cost = move ? p.pivot_cost : 1;
            for (int c = 0; c < cost && r - c > 0; c++) { o.tension += 1 - q; o.active++; o.at[H - r + c] += 1 - q; o.alive[H - r + c]++; }
            r -= cost;
            if (move) { left = std::min(N, left + int(std::lround(p.loss*(N - left)))); good = g.next() < p.prior; q = p.prior; s = f = 0; pivots++; continue; }
            const bool ok = g.next() < (good ? p.good : p.bad); q = posterior(q, ok, p); left -= ok; (ok ? s : f)++;
        }
        r = std::max(r, 0); o.success += left == 0; if (left == 0) o.to_success += H - r;
        o.partial += double(N - left)/N; o.minutes += H - r; o.pivots += pivots;
    }
    delete best;
    if (o.success > 0) o.to_success /= o.success;
    for (double * x : {&o.success, &o.partial, &o.minutes, &o.pivots, &o.stopped}) *x /= trials;
    o.tension = o.active > 0 ? o.tension/o.active : NAN;
    for (int i = 0; i <= H; i++) o.at[i] = o.alive[i] ? o.at[i]/o.alive[i] : NAN;
    for (auto & x : o.alive) x /= trials;
    return o;
}
#define CHECK(x) do { if (!(x)) { printf("FAILED line %d: %s\n", __LINE__, #x); return 1; } } while (0)
int test() {
    const Params p; Rng g; Tail A(.6);
    CHECK(A(5, 0) == 1 && A(0, 1) == 0 && A(3, 4) == 0 && fabs(A(2, 1) - .84) < 1e-12 && fabs(A(3, 3) - .216) < 1e-12);
    CHECK(fabs(posterior(.45, true, p) - .27/(.27 + .066)) < 1e-12 && fabs(posterior(.45, false, p) - .18/(.18 + .484)) < 1e-12);
    CHECK(run(10, 5, PERSIST, p, g, 1000).success == 0);                                  // more units than minutes
    Out o = run(10, 5, ADAPT, p, g, 1000); CHECK(o.minutes == 0 && o.stopped == 1);       // and the adaptive worker says so at once
    for (auto pol : {PERSIST, ADAPT, OPTIMAL}) { o = run(4, 30, pol, p, g, 5000); CHECK(o.minutes <= 30 && o.to_success <= 30 && o.partial >= o.success); }
    Params sure; sure.good = 1; sure.prior = 1 - 1e-12; o = run(4, 60, ADAPT, sure, g, 200); CHECK(o.success == 1 && o.minutes == 4);   // ends when it is done
    Params lose = p; lose.loss = 1; CHECK(run(10, 30, ADAPT, lose, g, 20000).success < run(10, 30, ADAPT, p, g, 20000).success - .01);  // a pivot keeps progress by default
    Optimal z(30, 10, p); o = run(10, 30, OPTIMAL, p, g, 200000); CHECK(fabs(o.success - z.v[z.at(30, 10, 0, 0)]) < .005);  // simulated = computed
    CHECK(z.v[z.at(30, 10, 0, 0)] + .003 > run(10, 30, ADAPT, p, g, 200000).success);
    puts("ok"); return 0;
}
int main(int c, char ** v) {
    const char * m = c > 1 ? v[1] : "table"; const Params p; const int Hs[] = {5, 15, 30, 60, 120}, Ks[] = {4, 10, 24};
    if (!strcmp(m, "test")) return test();
    if (!strcmp(m, "table")) {
        Rng g; puts("| K | H | policy | success | partial | minutes | to success | tension | pivots | stopped early |\n|--:|--:|---|--:|--:|--:|--:|--:|--:|--:|");
        std::vector<Out> keep;
        for (int k : Ks) for (int h : Hs) for (auto pol : {PERSIST, ADAPT}) { Out o = run(k, h, pol, p, g, 20000); if (k == 10 && pol == ADAPT) keep.push_back(o);
            printf("| %d | %d | %s | %.1f%% | %.1f%% | %.1f | %.1f | %.1f%% | %.2f | %.1f%% |\n", k, h, pol ? "adaptive" : "persistent", 100*o.success, 100*o.partial, o.minutes, o.to_success, 100*o.tension, o.pivots, 100*o.stopped); }
        Rng g2; g2.s = 1; puts("\n| K | H | best possible | adaptive rule | persistent |\n|--:|--:|--:|--:|--:|");
        for (int k : Ks) for (int h : Hs) { Optimal z(h, k, p); printf("| %d | %d | %.1f%% | %.1f%% | %.1f%% |\n", k, h, 100*z.v[z.at(h, k, 0, 0)], 100*run(k, h, ADAPT, p, g2, 50000).success, 100*run(k, h, PERSIST, p, g2, 50000).success); }
        puts("\nadaptive, K=10: mean tension of the runs still active in minute m (share still active)\n| minute | H=30 | H=60 | H=120 |\n|--:|--:|--:|--:|");
        for (int i : {0, 2, 4, 6, 9, 14, 19, 24, 29}) printf("| %d | %.0f%% (%.0f%%) | %.0f%% (%.0f%%) | %.0f%% (%.0f%%) |\n", i + 1, 100*keep[2].at[i], 100*keep[2].alive[i], 100*keep[3].at[i], 100*keep[3].alive[i], 100*keep[4].at[i], 100*keep[4].alive[i]);
        return 0;
    }
    puts("K=10. Adaptive minus persistent success, points, at H=15/30/60/120; mean tension of the adaptive worker at 60 and 120");
    auto line = [&](const char * n, double x, Params q) { Rng g; printf("| %s | %.2f |", n, x); double T[2]; for (int h : {15, 30, 60, 120}) { Out a = run(10, h, ADAPT, q, g, 20000), b = run(10, h, PERSIST, q, g, 20000); printf(" %+.1f |", 100*(a.success - b.success)); if (h >= 60) T[h == 120] = a.tension; } printf(" %.0f%% | %.0f%% |\n", 100*T[0], 100*T[1]); };
    for (double x : {.2, .45, .7}) { Params q; q.prior = x; line("prior good", x, q); }
    for (double x : {.02, .06, .12, .3}) { Params q; q.bad = x; line("bad route", x, q); }
    for (int x : {1, 3, 6}) { Params q; q.pivot_cost = x; line("pivot cost", x, q); }
    for (double x : {0., .5, 1.}) { Params q; q.loss = x; line("progress lost", x, q); }
    for (double x : {0., .02, .1}) { Params q; q.margin = x; line("pivot margin", x, q); }
}
