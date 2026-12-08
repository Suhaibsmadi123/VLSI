import csv
import time
import tracemalloc
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# Start tracking execution time and memory usage
start_time = time.perf_counter()
tracemalloc.start()

# --- Transistor Parameters ---
Vdd = 5.0
Vtn = 0.5
Vtp = -1.0

# Channel Dimensions (in meters)
W = 10e-6          # Channel Width = 10 um
L = 10e-6          # Channel Length = 10 um (W/L = 1.0; set L = 1e-6 for W/L = 10)
W_over_L = W / L   # Aspect ratio

# Reference operating point to calculate beta
# Equation: Id = 0.5 * beta * (Vgs - Vt)^2  =>  beta = ((2 * Id) / (Vgs - Vt)^2) * (W / L)
Vgs_ref = 2.0      # Reference gate-source voltage (V)
Id_ref = 1.125e-3  # Reference saturation current (A) -> gives beta = 1e-3 when W/L = 1.0

def calculate_beta(Id, Vgs, Vt, W, L):
    """Calculates transconductance parameter beta from saturation current, W, and L."""
    v_ov = abs(Vgs) - abs(Vt)
    if v_ov <= 0:
        raise ValueError("Device is in cutoff (|Vgs| <= |Vt|); cannot calculate beta.")
    if L <= 0 or W <= 0:
        raise ValueError("Channel width W and length L must be positive.")
    beta_base = (2.0 * Id) / (v_ov ** 2)
    return beta_base * (W / L)

beta = calculate_beta(Id_ref, Vgs_ref, Vtn, W, L)

V_sweep = np.linspace(0, Vdd, 500)
Vout = np.linspace(0, Vdd, 500)
Vin_values = [0, 1, 2, 3, 4, 5]
colors = ['red', 'orange', 'blue', 'green', 'purple', 'brown']

# ==========================================
# Create 4 Separate I-V Figures + Pinch-Off Figure + Continuity Check Figure
# ==========================================
fig1, ax1 = plt.subplots(figsize=(7, 5.5))
fig2, ax2 = plt.subplots(figsize=(7, 5.5))
fig3, ax3 = plt.subplots(figsize=(7, 5.5))
fig4, ax4 = plt.subplots(figsize=(7, 5.5))
fig5, ax5 = plt.subplots(figsize=(7.5, 5.5))  # Dedicated Pinch-Off figure
fig6, ax6 = plt.subplots(figsize=(7.5, 5.5))  # Continuity Check figure

figs = [fig1, fig2, fig3, fig4]
axs = [ax1, ax2, ax3, ax4]

# Lists to collect pinch-off coordinates and CSV rows
n_pinch_pts = []
p_pinch_fig1 = []
p_pinch_fig2 = []
p_pinch_fig3 = []
p_pinch_fig4 = []
csv_rows = []

for i, Vin in enumerate(Vin_values):
    color = colors[i]

    # --- nMOS Calculations ---
    Vgsn = Vin
    Idsn = np.zeros_like(V_sweep)
    v_pinch_n = max(0.0, Vgsn - Vtn)
    i_pinch_n = 0.5 * beta * (v_pinch_n**2) * 1000 if Vgsn > Vtn else 0.0

    if Vgsn > Vtn:
        n_pinch_pts.append((v_pinch_n, i_pinch_n, Vin, color))

        lin_n = V_sweep < v_pinch_n
        sat_n = ~lin_n
        Idsn[lin_n] = beta * ((Vgsn - Vtn) * V_sweep[lin_n] - 0.5 * V_sweep[lin_n]**2)
        Idsn[sat_n] = 0.5 * beta * (Vgsn - Vtn)**2

        # Plot nMOS curves & pinch-off points ('o') across all 4 I-V figures
        for ax in axs:
            ax.plot(V_sweep, Idsn * 1000, color=color, linewidth=1.5)
            ax.plot(v_pinch_n, i_pinch_n, marker='o', markersize=7,
                    color=color, markeredgecolor='black', zorder=5)

        ax3.text(Vout[-1] + 0.08, Idsn[-1] * 1000, f'$V_{{in}}={Vin}V$',
                 color=color, va='center', fontsize=9)

        # --- Figure 6: Continuity Check Window Around Pinch-Off (±0.5V) ---
        v_win = np.linspace(max(0.05, v_pinch_n - 0.5), v_pinch_n + 0.5, 25)
        id_win = np.where(
            v_win < v_pinch_n,
            beta * ((Vgsn - Vtn) * v_win - 0.5 * v_win**2),
            0.5 * beta * (Vgsn - Vtn)**2
        ) * 1000  # mA

        ax6.plot(v_win, id_win, marker='o', markersize=4.5, linewidth=1.5,
                 color=color, label=f'$V_{{gs}} = {Vin}V$')
        ax6.plot(v_pinch_n, i_pinch_n, marker='o', markersize=8,
                 color='black', zorder=6)

    # --- pMOS Calculations ---
    Vgsp = Vin - Vdd
    Vdsp_sweep = -V_sweep
    Idsp = np.zeros_like(V_sweep)
    v_pinch_p = max(0.0, abs(Vgsp) - abs(Vtp))
    i_pinch_p = 0.5 * beta * (v_pinch_p**2) * 1000 if abs(Vgsp) > abs(Vtp) else 0.0

    if abs(Vgsp) > abs(Vtp):
        lin_p = V_sweep < v_pinch_p
        sat_p = ~lin_p
        Idsp[lin_p] = beta * ((abs(Vgsp) - abs(Vtp)) * V_sweep[lin_p] - 0.5 * V_sweep[lin_p]**2)
        Idsp[sat_p] = 0.5 * beta * (abs(Vgsp) - abs(Vtp))**2

        # Figure 1: Original (Q3)
        ax1.plot(Vdsp_sweep, -Idsp * 1000, color=color, linewidth=1.5)
        ax1.plot(-v_pinch_p, -i_pinch_p, marker='s', markersize=7,
                 color=color, markeredgecolor='black', zorder=5)
        p_pinch_fig1.append((-v_pinch_p, -i_pinch_p, Vin, color))

        # Figure 2: Flipped vertically
        ax2.plot(Vdsp_sweep, Idsp * 1000, color=color, linewidth=1.5)
        ax2.plot(-v_pinch_p, i_pinch_p, marker='s', markersize=7,
                 color=color, markeredgecolor='black', zorder=5)
        p_pinch_fig2.append((-v_pinch_p, i_pinch_p, Vin, color))

        # Figure 3: Shifted to Vout (Vdd - |Vdsp|)
        abs_Vdsp = Vdd - Vout
        abs_Idsp = np.zeros_like(Vout)
        lin_p3 = abs_Vdsp < v_pinch_p
        sat_p3 = ~lin_p3
        abs_Idsp[lin_p3] = beta * ((abs(Vgsp) - abs(Vtp)) * abs_Vdsp[lin_p3] - 0.5 * abs_Vdsp[lin_p3]**2)
        abs_Idsp[sat_p3] = 0.5 * beta * (abs(Vgsp) - abs(Vtp))**2

        ax3.plot(Vout, abs_Idsp * 1000, color=color, linewidth=1.5)
        ax3.plot(Vdd - v_pinch_p, i_pinch_p, marker='s', markersize=7,
                 color=color, markeredgecolor='black', zorder=5)
        p_pinch_fig3.append((Vdd - v_pinch_p, i_pinch_p, Vin, color))
        ax3.text(Vout[0] - 0.08, abs_Idsp[0] * 1000, f'$V_{{in}}={Vin}V$',
                 color=color, ha='right', va='center', fontsize=9)

        # Figure 4: Shifted right by Vdd
        ax4.plot(Vdsp_sweep + Vdd, -Idsp * 1000, color=color, linewidth=1.5)
        ax4.plot(-v_pinch_p + Vdd, -i_pinch_p, marker='s', markersize=7,
                 color=color, markeredgecolor='black', zorder=5)
        p_pinch_fig4.append((-v_pinch_p + Vdd, -i_pinch_p, Vin, color))

    # --- Collect Sweep Rows for CSV Export ---
    for idx_v, v_val in enumerate(V_sweep):
        n_reg = "Cutoff" if Vgsn <= Vtn else ("Linear" if v_val < v_pinch_n else "Saturation")
        p_reg = "Cutoff" if abs(Vgsp) <= abs(Vtp) else ("Linear" if v_val < v_pinch_p else "Saturation")
        csv_rows.append([
            Vin,
            round(v_val, 4),
            round(Idsn[idx_v] * 1000, 6),
            n_reg,
            round(v_pinch_n, 4),
            round(i_pinch_n, 6),
            round(-v_val, 4),
            round(-Idsp[idx_v] * 1000, 6),
            p_reg,
            round(-v_pinch_p, 4),
            round(-i_pinch_p, 6)
        ])

# Connect all nMOS pinch-off points with a line on Figures 1-4
if n_pinch_pts:
    nx, ny, _, _ = zip(*n_pinch_pts)
    for ax in axs:
        ax.plot(nx, ny, color='black', linestyle='--', linewidth=1.6, zorder=4)

# Connect all pMOS pinch-off points with a line on Figures 1-4
p_pinch_lists = [p_pinch_fig1, p_pinch_fig2, p_pinch_fig3, p_pinch_fig4]
for ax, p_pts in zip(axs, p_pinch_lists):
    if p_pts:
        px, py, _, _ = zip(*p_pts)
        ax.plot(px, py, color='dimgray', linestyle='-.', linewidth=1.6, zorder=4)

# Formatting Axes & Saving Figures 1-4
titles = [
    '1. Original I-V + Pinch-Off',
    '2. pMOS Flipped + Pinch-Off',
    '3. Current vs. $V_{out}$ + Pinch-Off',
    '4. pMOS Shifted Right + Pinch-Off'
]
xlabels = ['$V_{dsn}$ / $V_{dsp}$ (V)', '$V_{dsn}$ / $V_{dsp}$ (V)', '$V_{out}$ (V)', 'Voltage (V)']
ylabels = ['$I_{dsn}$ / $I_{dsp}$ (mA)', '$I_{dsn}$ / $|I_{dsp}|$ (mA)', '$I_{dsn}, |I_{dsp}|$ (mA)', '$I_{dsn}$ / $I_{dsp}$ (mA)']
xlims = [(-Vdd, Vdd), (-Vdd, Vdd), (-0.7, Vdd + 0.7), (0, Vdd)]
filenames = [
    'fig1_original_iv.png',
    'fig2_pmos_flipped.png',
    'fig3_current_vs_vout.png',
    'fig4_pmos_shifted_right.png'
]

legend_elements = [
    Line2D([0], [0], color=colors[i], lw=2, label=f'Vin = {Vin} V')
    for i, Vin in enumerate(Vin_values)
] + [
    Line2D([0], [0], marker='o', color='black', linestyle='--', lw=1.6, label='nMOS Pinch-Off Line',
           markerfacecolor='gray', markeredgecolor='k', markersize=7),
    Line2D([0], [0], marker='s', color='dimgray', linestyle='-.', lw=1.6, label='pMOS Pinch-Off Line',
           markerfacecolor='gray', markeredgecolor='k', markersize=7)
]

for idx, (fig, ax) in enumerate(zip(figs, axs)):
    ax.axhline(0, color='black', linewidth=1.2)
    ax.axvline(0, color='black', linewidth=1.2)
    ax.set_title(titles[idx], fontweight='bold')
    ax.set_xlabel(xlabels[idx])
    ax.set_ylabel(ylabels[idx])
    ax.set_xlim(xlims[idx])
    ax.grid(alpha=0.3)

    ax.legend(handles=legend_elements, loc='upper center', bbox_to_anchor=(0.5, -0.15), ncol=4, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(filenames[idx], dpi=180, bbox_inches='tight')

# ==========================================
# FIGURE 5: Dedicated Pinch-Off Only Figure
# ==========================================
if n_pinch_pts:
    nx, ny, _, _ = zip(*n_pinch_pts)
    ax5.plot(nx, ny, color='black', linestyle='--', linewidth=1.8, zorder=4)
    for x, y, vin, c in n_pinch_pts:
        ax5.plot(x, y, marker='o', markersize=8, color=c, markeredgecolor='black', zorder=5)
        ax5.annotate(f'$V_{{in}}={vin}V$\n({x:.1f}V, {y:.2f}mA)',
                     (x, y), textcoords='offset points', xytext=(8, -4),
                     fontsize=8, color=c, fontweight='bold')

if p_pinch_fig1:
    px, py, _, _ = zip(*p_pinch_fig1)
    ax5.plot(px, py, color='dimgray', linestyle='-.', linewidth=1.8, zorder=4)
    for x, y, vin, c in p_pinch_fig1:
        ax5.plot(x, y, marker='s', markersize=8, color=c, markeredgecolor='black', zorder=5)
        ax5.annotate(f'$V_{{in}}={vin}V$\n({x:.1f}V, {y:.2f}mA)',
                     (x, y), textcoords='offset points', xytext=(-8, 6),
                     ha='right', fontsize=8, color=c, fontweight='bold')

ax5.axhline(0, color='black', linewidth=1.2)
ax5.axvline(0, color='black', linewidth=1.2)
ax5.set_title('5. Pinch-Off Locus Only (nMOS & pMOS)', fontweight='bold')
ax5.set_xlabel('Pinch-Off Voltage $V_{dsn,sat}$ / $V_{dsp,sat}$ (V)')
ax5.set_ylabel('Pinch-Off Current $I_{dsn,sat}$ / $I_{dsp,sat}$ (mA)')
ax5.set_xlim(-Vdd - 0.8, Vdd + 1.2)
ax5.set_ylim(-10, 12)
ax5.grid(alpha=0.3)

ax5.legend(handles=legend_elements, loc='upper center', bbox_to_anchor=(0.5, -0.15), ncol=4, fontsize=8.5)
fig5.tight_layout()
fig5.savefig('fig5_pinch_off_only.png', dpi=180, bbox_inches='tight')

# ==========================================
# FIGURE 6: Continuity Check Across Vds = Vgs - Vtn
# ==========================================
ax6.set_title('6. Continuity Check Across $V_{ds} = V_{gs} - V_{tn}$', fontweight='bold')
ax6.set_xlabel('$V_{ds}$ (V)')
ax6.set_ylabel('$I_{ds}$ (mA)')
ax6.set_xlim(-0.2, Vdd + 0.3)
ax6.set_ylim(-0.5, 11)
ax6.grid(alpha=0.3)
ax6.legend(loc='upper left', fontsize=9.5)

fig6.tight_layout()
fig6.savefig('fig6_continuity_check.png', dpi=180, bbox_inches='tight')

# Stop tracking time and memory before writing final CSV & displaying plots
current_mem, peak_mem = tracemalloc.get_traced_memory()
tracemalloc.stop()
elapsed_time = time.perf_counter() - start_time

# Save Experiment Data with Summary Metrics Placed on the Right of the Table
csv_filename = 'mosfet_experiment_results.csv'
csv_headers = [
    'Vin (V)',
    'Vdsn (V)', 'Idsn (mA)', 'nMOS_Region', 'nMOS_Vpinch (V)', 'nMOS_Ipinch (mA)',
    'Vdsp (V)', 'Idsp (mA)', 'pMOS_Region', 'pMOS_Vpinch (V)', 'pMOS_Ipinch (mA)',
    '',  # Spacer column separating the main table from the summary block
    'EXPERIMENT SUMMARY', 'VALUE'
]

summary_side_items = [
    ['Dimensions', f'W = {W * 1e6:.2f} um, L = {L * 1e6:.2f} um (W/L = {W_over_L:.2f})'],
    ['Calculated Beta', f'{beta:.6f} A/V^2'],
    ['CSV Saved', f'{csv_filename} ({len(csv_rows)} rows)'],
    ['Execution Time', f'{elapsed_time:.4f} s ({elapsed_time * 1000:.2f} ms)'],
    ['Current Memory', f'{current_mem / 1024:.2f} KB ({current_mem / (1024**2):.3f} MB)'],
    ['Peak Memory', f'{peak_mem / 1024:.2f} KB ({peak_mem / (1024**2):.3f} MB)']
]

# Attach the summary block to the right side of the first 6 data rows
for idx, row in enumerate(csv_rows):
    if idx < len(summary_side_items):
        row.extend([''] + summary_side_items[idx])
    else:
        row.extend(['', '', ''])

with open(csv_filename, mode='w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(csv_headers)
    writer.writerows(csv_rows)

print("-" * 65)
print(f"Dimensions     : W = {W * 1e6:.2f} um, L = {L * 1e6:.2f} um (W/L = {W_over_L:.2f})")
print(f"Calculated Beta: {beta:.6f} A/V^2")
print(f"CSV Saved      : {csv_filename} ({len(csv_rows)} rows)")
print(f"Execution Time : {elapsed_time:.4f} s ({elapsed_time * 1000:.2f} ms)")
print(f"Current Memory : {current_mem / 1024:.2f} KB ({current_mem / (1024**2):.3f} MB)")
print(f"Peak Memory    : {peak_mem / 1024:.2f} KB ({peak_mem / (1024**2):.3f} MB)")
print("-" * 65)

# Preview sample rows from the generated CSV in the terminal
print("\nCSV Preview (Sample Sweep Points):")
print(f"{'Vin':>4} | {'Vdsn':>6} | {'Idsn(mA)':>9} | {'nRegion':<10} | {'Vdsp':>6} | {'Idsp(mA)':>9} | {'pRegion':<10}")
print("-" * 65)
for row in csv_rows[::250]:
    print(f"{row[0]:>4} | {row[1]:>6.2f} | {row[2]:>9.4f} | {row[3]:<10} | {row[6]:>6.2f} | {row[7]:>9.4f} | {row[8]:<10}")

plt.show()