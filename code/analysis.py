"""ECO346 Assignment 4 - foreign remittances across Pakistan's districts (PSLM 2019-20).
Reg FA24-BED-028 -> k = ((28-1) mod 126)+1 = 28. Everything is read from the course repository."""
import io, requests, numpy as np, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import mapclassify as mc

BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
def get(p): return requests.get(BASE + p, timeout=120).content
codes = pd.read_csv(io.BytesIO(get("geo/pslm2019_district_codes.csv")))
hh    = pd.read_csv(io.BytesIO(get("pslm_hh_subset.csv")))
dmap  = gpd.read_file(io.BytesIO(get("geo/pak_districts_pslm2019.gpkg")))

N = 28
k = ((N - 1) % 126) + 1
focus = codes.iloc[k - 1]
FD = int(focus.dist_code)
print(f"k = {k}; focus district = {focus.pslm_name} (dist_code {FD})")

# remittance indicator: >0 = receives; missing stays missing and is left out of every share
hh["recv"] = np.where(hh.hh_inc_remit_for.isna(), np.nan, (hh.hh_inc_remit_for > 0).astype(float))
ok = hh[hh.recv.notna()].copy()
print("households:", len(hh), "| with missing remittance value (dropped):", len(hh) - len(ok))

# ======== Q1 ========
def wshare(d): return np.average(d.recv, weights=d.hhweight)
dist = ok.groupby("dist_code").apply(wshare, include_groups=False).rename("share").to_frame()
dist["n_hh"] = hh.groupby("dist_code").size()               # households in the file (matches the codes file)
dist["n_used"] = ok.groupby("dist_code").size()
dist["share_pct"] = dist.share * 100
dist = dist.reset_index()
print("\n[Q1.1] districts:", len(dist))
m = dmap.merge(dist, on="dist_code", how="left")
has = m.share.notna()
print("[Q1.2] map units with a value:", int(has.sum()), "of", len(m))
print("       districts with < 50 households:", int((dist.n_hh < 50).sum()))
print("       districts with share exactly zero:", int((dist.share == 0).sum()))
print("       (check: < 50 using households actually used:", int((dist.n_used < 50).sum()), ")")

# ======== Q2.1 quantile breaks ========
y = dist.share_pct.values
qb = np.quantile(y, [0.2, 0.4, 0.6, 0.8, 1.0])
print("\n[Q2.1] five-class quantile break values (upper bounds, %):", np.round(qb, 3))
print("       lowest 20% / 40% quantile coincide?", qb[0] == qb[1], "| share of districts at zero:", round((y == 0).mean() * 100, 1), "%")
qc = mc.Quantiles(y, k=5)
print("       class sizes under quantiles:", np.bincount(qc.yb), "| zeros:", int((y == 0).sum()), "| values in (0, 0.771]:", int(((y > 0) & (y <= qb[1])).sum()))
try:
    print("       mapclassify Quantiles k=5 ->", mc.Quantiles(y, k=5).bins)
except Exception as e: print("       Quantiles error:", e)

# ======== Q2.2 own classification + Fisher-Jenks ========
nz = y[y > 0]
own_inner = np.quantile(nz, [0.25, 0.5, 0.75])
own_bins = [0.0] + list(own_inner) + [y.max()]            # class 1: exactly zero; classes 2-5: quartiles of the non-zero values
def own_class(v):
    if v == 0: return 0
    return 1 + int(np.searchsorted(own_inner, v, side="left"))
dist["own_cls"] = dist.share_pct.map(own_class)
fj = mc.FisherJenks(y, k=5)
dist["fj_cls"] = fj.yb
print("\n[Q2.2] own classification: class 1 = exactly 0; upper bounds of classes 2-5 (%):", np.round(list(own_inner) + [y.max()], 2))
print("       Fisher-Jenks upper bounds (%):", np.round(fj.bins, 2), "| class counts:", np.bincount(fj.yb))
print("       own class counts:", dist.own_cls.value_counts().sort_index().tolist())

m = dmap.merge(dist, on="dist_code", how="left")
PROJ = "+proj=aea +lat_1=25 +lat_2=37 +lat_0=30 +lon_0=70 +datum=WGS84 +units=m"
PROJ_NAME = "Albers equal-area conic (25N, 37N; centre 70E)"
SRC = "PSLM 2019-20 (household file, weighted by hhweight)"
mp = m.to_crs(PROJ)
pal = plt.get_cmap("YlOrRd")(np.linspace(0.12, 0.95, 5))
small = mp[mp.n_hh < 50]

def class_map(ax, col, labels, title):
    mp.plot(ax=ax, color="lightgray", edgecolor="white", linewidth=0.3)          # not surveyed / no data
    for c in range(5):
        sub = mp[mp[col] == c]
        if len(sub): sub.plot(ax=ax, color=pal[c], edgecolor="white", linewidth=0.3)
    ns = mp[mp.share.isna()]
    for _, r in ns.iterrows():
        if r.district in ("Gilgit-Baltistan", "Azad Jammu and Kashmir"):
            p = r.geometry.representative_point(); ax.annotate("not surveyed", (p.x, p.y), fontsize=6, ha="center", color="dimgray")
    pts = small.geometry.representative_point()
    ax.scatter(pts.x, pts.y, s=9, c="k", marker="o", zorder=5)
    h = [Patch(facecolor=pal[i], label=labels[i]) for i in range(5)]
    h += [Patch(facecolor="lightgray", label="Gray = not surveyed"), Line2D([], [], marker="o", color="k", ls="", ms=4, label="Dot = fewer than 50 households")]
    ax.legend(handles=h, title="Households receiving foreign remittances (%)", loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=2, fontsize=7, title_fontsize=7, frameon=False)
    ax.set_title(title, fontsize=8); ax.set_axis_off()

edges = [0] + list(own_inner) + [y.max()]
own_lab = ["0 (exactly zero)"] + [f"above {edges[i]:.1f} to {edges[i+1]:.1f}" for i in range(4)]
fj_edges = [y.min()] + list(fj.bins)
fj_lab = [f"{fj_edges[i]:.1f} to {fj_edges[i+1]:.1f}" for i in range(5)]
fig, axs = plt.subplots(1, 2, figsize=(15, 8.5))
class_map(axs[0], "own_cls", own_lab, f"Own classification (zero as its own class)\nHouseholds receiving foreign remittances (%), 2019-20\nSource: PSLM 2019-20. Projection: {PROJ_NAME}")
class_map(axs[1], "fj_cls", fj_lab, f"Fisher-Jenks, 5 classes\nHouseholds receiving foreign remittances (%), 2019-20\nSource: PSLM 2019-20. Projection: {PROJ_NAME}")
fig.tight_layout(); fig.savefig("figures/q2_own_vs_fisher_jenks.svg", bbox_inches="tight"); plt.close(fig)

# ======== Q3 provinces ========
pmap = {1: "Khyber Pakhtunkhwa", 2: "Punjab (incl. Islamabad)", 3: "Sindh", 4: "Balochistan"}
prov = ok.groupby("prov_code").apply(wshare, include_groups=False) * 100
print("\n[Q3.1] weighted provincial shares (%):")
for kk, v in prov.items(): print(f"   {pmap[kk]:28s} {v:.1f}")
dd = dist.merge(ok.groupby("dist_code").prov_code.first().rename("prov_code").reset_index(), on="dist_code")
dd["prov_share"] = dd.prov_code.map(prov)
dd["gap"] = dd.share_pct - dd.prov_share
print("   largest district gaps vs own province (pp):")
print(dd.assign(name=dd.dist_code.map(dmap.dropna(subset=["dist_code"]).set_index("dist_code").district)).sort_values("gap", key=abs, ascending=False).head(8)[["name", "prov_code", "share_pct", "prov_share", "gap", "n_hh"]].round(1).to_string(index=False))

pm = dmap.copy()
pm["pg"] = pm.province.replace({"Islamabad": "Punjab"})
pgeo = pm[pm.pg.isin(["Khyber Pakhtunkhwa", "Punjab", "Sindh", "Balochistan"])].dissolve(by="pg").reset_index()
name2code = {"Khyber Pakhtunkhwa": 1, "Punjab": 2, "Sindh": 3, "Balochistan": 4}
pgeo["share_pct"] = pgeo.pg.map(name2code).map(prov)
vmax = float(y.max()); cmap = "YlOrRd"
fig, axs = plt.subplots(1, 2, figsize=(14, 7))
for ax, g, col, t in [(axs[0], m.to_crs(PROJ), "share_pct", "District level"), (axs[1], pgeo.to_crs(PROJ), "share_pct", "Province level")]:
    mp.plot(ax=ax, color="lightgray", edgecolor="none")
    g.plot(ax=ax, column=col, cmap=cmap, vmin=0, vmax=vmax, edgecolor="white", linewidth=0.3, missing_kwds={"color": "lightgray"})
    ax.set_title(f"{t}: households receiving foreign remittances (%), 2019-20\nSource: PSLM 2019-20. Projection: {PROJ_NAME}", fontsize=8); ax.set_axis_off()
sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, vmax)); sm._A = []
cb = fig.colorbar(sm, ax=axs, orientation="horizontal", shrink=0.5, pad=0.03); cb.set_label("Households receiving foreign remittances, % (common scale; gray = not surveyed)")
fig.savefig("figures/q3_province_vs_district.svg", bbox_inches="tight"); plt.close(fig)

# ======== Q4 focus district ========
f = dist[dist.dist_code == FD].iloc[0]
print(f"\n[Q4.1] focus {focus.pslm_name} ({FD}): share = {f.share_pct:.2f}% | households = {int(f.n_hh)} | FJ class = {int(f.fj_cls) + 1} | own class = {int(f.own_cls) + 1}")
print("       FJ class edges (%):", np.round(fj_edges, 2))
print("       households in focus district receiving (unweighted):", int(ok[(ok.dist_code == FD)].recv.sum()), "of", int((ok.dist_code == FD).sum()))

# ======== Q5 redesign: sorted dot plot with 95% intervals (Kish effective n, Wilson) ========
def ci(d):
    w = d.hhweight.values; p = np.average(d.recv, weights=w); ne = w.sum() ** 2 / (w ** 2).sum(); z = 1.96
    c = (p + z * z / (2 * ne)) / (1 + z * z / ne); h = z * np.sqrt(p * (1 - p) / ne + z * z / (4 * ne * ne)) / (1 + z * z / ne)
    return pd.Series({"lo": max(0, c - h) * 100, "hi": (c + h) * 100, "n_eff": ne})
cis = ok.groupby("dist_code").apply(ci, include_groups=False).reset_index()
dist2 = dist.merge(cis, on="dist_code").merge(dmap[["dist_code", "district"]], on="dist_code").sort_values("share_pct").reset_index(drop=True)
fig, ax = plt.subplots(figsize=(13, 6))
xs = np.arange(len(dist2)); sm_mask = dist2.n_hh < 50
ax.vlines(xs, dist2.lo, dist2.hi, color=np.where(sm_mask, "firebrick", "gray"), lw=1)
ax.scatter(xs[~sm_mask], dist2.share_pct[~sm_mask], s=14, c="navy", zorder=3, label="District estimate (50+ households)")
ax.scatter(xs[sm_mask], dist2.share_pct[sm_mask], s=22, c="firebrick", zorder=3, label="Fewer than 50 households")
fi = dist2.index[dist2.dist_code == FD][0]
ax.scatter([fi], [dist2.share_pct[fi]], s=90, facecolors="none", edgecolors="green", lw=2, zorder=4, label=f"Focus: {focus.pslm_name.title()}")
ax.set_xlabel("Districts, sorted from lowest to highest share (126 surveyed districts)"); ax.set_ylabel("Households receiving foreign remittances (%)")
ax.set_title("Foreign-remittance receipt by district with 95% intervals, PSLM 2019-20\nSource: " + SRC + ". Intervals: Wilson, Kish effective sample size", fontsize=9)
ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig("figures/q5_redesign_intervals.svg", bbox_inches="tight"); plt.close(fig)
wide = dist2.assign(width=dist2.hi - dist2.lo)
print("\n[Q5] interval width (pp): median =", round(wide.width.median(), 1), "| small-sample districts median =", round(wide[sm_mask].width.median(), 1))
print("     districts whose interval overlaps the next FJ break neighbours: ", int(((dist2.lo < fj.bins[0]) & (dist2.hi > fj.bins[0])).sum()), "straddle break 1")
print("     focus interval:", round(dist2.lo[fi], 1), "to", round(dist2.hi[fi], 1))
dist2.to_csv("figures/district_shares.csv", index=False)
