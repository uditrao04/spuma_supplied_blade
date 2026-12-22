%% ========================================================================
%  generate_200_smooth_nrel5mw_stl.m
%  Generates N = 200 Maximin LHS NREL 5 MW Wind Turbine Blade Geometries
%  as Smooth, Watertight Binary STL Files (for OpenFOAM v2412 RANS CFD)
%
%  Author  : P. Emmanuel Nicolas (CMRG250204)
%  MATLAB  : R2024b (uses Statistics & Machine Learning Toolbox for lhsdesign)
%            Includes automatic fallback if toolbox is unavailable.
%% ========================================================================
clear; clc; close all;

%% 1. User Settings & Output Folder
N_designs   = 200;                  % Total LHS blade variants
N_span      = 180;                  % Smooth spanwise loft stations
N_chord_pts = 160;                  % Points around closed airfoil loop (even)
rng_seed    = 2026;                 % Deterministic seed for reproducibility

out_dir = fullfile(pwd, 'STL_200_Smooth_Blades');
if ~exist(out_dir, 'dir')
    mkdir(out_dir);
end

%% 2. Baseline NREL 5 MW Reference Blade (32 Stations)
R_hub = 1.50;
R_tip = 63.00;
L_act = R_tip - R_hub;              % 61.50 m active span

% [r (m), chord c_base (m), twist theta_base (deg), thickness ratio t/c (%)]
ref32 = [
    1.5000, 3.542, 13.308, 100.0;
    2.8667, 3.542, 13.308, 100.0;
    4.4400, 3.854, 13.308,  85.0;
    6.2600, 4.167, 13.308,  65.0;
    8.0800, 4.557, 13.308,  48.0;
   10.7300, 4.652, 13.308,  40.5;
   11.7500, 4.458, 11.480,  35.0;
   13.6900, 4.249, 10.162,  30.0;
   18.6800, 4.007,  9.011,  25.0;
   20.3100, 3.748,  7.795,  25.0;
   22.2500, 3.502,  6.544,  24.0;
   24.0800, 3.256,  5.361,  21.0;
   25.9100, 3.010,  4.188,  18.0;
   27.7400, 2.764,  3.125,  18.0;
   29.5700, 2.518,  2.319,  18.0;
   31.4000, 2.313,  1.526,  18.0;
   33.2300, 2.086,  0.863,  18.0;
   35.0100, 1.850,  0.530,  18.0;
   39.1200, 1.682,  0.370,  18.0;
   40.9500, 1.540,  0.250,  18.0;
   42.7800, 1.420,  0.106,  18.0;
   44.6100, 1.310,  0.000,  18.0;
   45.6300, 1.245,  0.000,  18.0;
   46.8400, 1.170,  0.000,  18.0;
   48.6700, 1.070,  0.000,  18.0;
   50.5000, 0.980,  0.000,  18.0;
   52.3300, 0.895,  0.000,  18.0;
   54.1600, 0.820,  0.000,  18.0;
   55.9900, 0.750,  0.000,  18.0;
   57.8200, 0.680,  0.000,  18.0;
   59.6500, 0.610,  0.000,  18.0;
   63.0000, 0.500,  0.000,  18.0
];

r_ref   = ref32(:,1);
eta_ref = (r_ref - R_hub) / L_act;
c_ref   = ref32(:,2);
tw_ref  = ref32(:,3);
tc_ref  = ref32(:,4) / 100.0;       % fraction in [0.18, 1.00]

%% 3. Generate 200 Maximin Latin Hypercube Samples (6 Design Variables)
% x = [s_c1, s_c2, s_c3, dth1, dth2, dth3]
lb = [0.80, 0.80, 0.80, -4.0, -4.0, -4.0];
ub = [1.20, 1.20, 1.20, +4.0, +4.0, +4.0];

rng(rng_seed, 'twister');
if exist('lhsdesign', 'file') == 2
    U = lhsdesign(N_designs, 6, 'criterion', 'maximin', 'iterations', 50);
else
    % Pure-MATLAB fallback stratified LHS
    U = zeros(N_designs, 6);
    for d = 1:6
        U(:,d) = (randperm(N_designs)' - rand(N_designs,1)) / N_designs;
    end
end
X = lb + U .* (ub - lb);

% Save Design_001 as exact baseline if you want to verify against baseline first
% (Comment out the line below if you want all 200 to be purely perturbed LHS)
% X(1,:) = [1.00, 1.00, 1.00, 0.0, 0.0, 0.0];

eta_cp = [0.00, 0.15, 0.55, 1.00];  % PCHIP control knots

%% 4. Precompute Cosine-Clustered Spanwise & Closed Airfoil Coordinates
beta_span = linspace(0, pi, N_span)';
eta_fine  = 0.5 * (1 - cos(beta_span));          % clustered at root & tip
r_fine    = R_hub + eta_fine * L_act;

c_base_f  = pchip(eta_ref, c_ref,  eta_fine);
tw_base_f = pchip(eta_ref, tw_ref, eta_fine);
tc_base_f = pchip(eta_ref, tc_ref, eta_fine);

% Closed cosine-clustered chordwise parameter (LE -> Upper -> TE -> Lower -> LE)
N_half   = N_chord_pts / 2;
ang_loop = linspace(0, 2*pi, N_chord_pts + 1);
ang_loop = ang_loop(1:end-1);                    % unique points (no seam dup)
s_xc     = 0.5 * (1 + cos(ang_loop));            % 1 (TE) -> 0 (LE) -> 1 (TE)
is_upper = sin(ang_loop) >= 0;

%% 5. Save LHS Design Matrix (CSV + MAT)
varNames = {'Design_ID','s_c1','s_c2','s_c3','dth1_deg','dth2_deg','dth3_deg'};
T = array2table([(1:N_designs)', X], 'VariableNames', varNames);
writetable(T, fullfile(out_dir, 'LHS_200_Designs.csv'));
save(fullfile(out_dir, 'LHS_200_Designs.mat'), 'X', 'lb', 'ub', 'eta_cp');

%% 6. Loop Over All 200 Designs & Export Watertight Binary STLs
fprintf('Generating %d smooth watertight NREL 5 MW STL blades...\n', N_designs);
tic;

for i = 1:N_designs
    sc_nodes = [1.00, X(i,1:3)];
    dt_nodes = [0.00, X(i,4:6)];

    % Smooth shape-preserving PCHIP scaling with locked root collar (eta <= 0.022)
    Sc_eta = pchip(eta_cp, sc_nodes, eta_fine);
    Dt_eta = pchip(eta_cp, dt_nodes, eta_fine);
    Sc_eta(eta_fine <= 0.022) = 1.00;
    Dt_eta(eta_fine <= 0.022) = 0.00;

    c_mod  = c_base_f  .* Sc_eta;
    tw_mod = tw_base_f + Dt_eta;

    % Build 3D lofted vertex grid: [N_span x N_chord_pts]
    Vx = zeros(N_span, N_chord_pts);
    Vy = zeros(N_span, N_chord_pts);
    Vz = zeros(N_span, N_chord_pts);

    for k = 1:N_span
        c_k  = c_mod(k);
        tw_k = deg2rad(tw_mod(k));
        tc_k = tc_base_f(k);

        % Smooth blend from circular root cylinder (tc=1.0) to cambered airfoil
        w_cyl = max(0, min(1, (tc_k - 0.35) / 0.65));

        % Airfoil half-thickness (NACA 4-digit scaled to local t/c)
        yt_af = 5.0 * min(tc_k, 0.35) * ( ...
            0.2969*sqrt(s_xc) - 0.1260*s_xc - 0.3516*s_xc.^2 ...
            + 0.2843*s_xc.^3 - 0.1036*s_xc.^4 );
        % Gentle camber decaying toward cylinder root
        yc_af = (1 - w_cyl) * 0.025 * sin(pi * s_xc);

        % Circular root cross-section centered at 0.5*c_k
        yt_cyl = 0.5 * sqrt(max(0, 1 - (2*s_xc - 1).^2));

        yt_blend = (1 - w_cyl) * yt_af + w_cyl * yt_cyl;
        yc_blend = yc_af;

        % Local 2D coordinates (pivot at pitch axis = 0.25*c_k)
        x_loc = (s_xc - 0.25) * c_k;
        y_loc = (yc_blend + (is_upper*2 - 1) .* yt_blend) * c_k;

        % Rotate by local aerodynamic twist angle
        Vx(k,:) = x_loc * cos(tw_k) - y_loc * sin(tw_k);
        Vy(k,:) = x_loc * sin(tw_k) + y_loc * cos(tw_k);
        Vz(k,:) = r_fine(k);
    end

    % Assemble vertices & watertight triangles (side skin + root/tip caps)
    verts = [Vx(:), Vy(:), Vz(:)];
    idxGrid = reshape(1:(N_span * N_chord_pts), N_span, N_chord_pts);

    n_side = 2 * (N_span - 1) * N_chord_pts;
    faces  = zeros(n_side + 2 * N_chord_pts, 3);
    fc = 0;

    % Side skin quads -> 2 triangles
    for k = 1:(N_span - 1)
        for j = 1:N_chord_pts
            jn = mod(j, N_chord_pts) + 1;
            v1 = idxGrid(k, j);
            v2 = idxGrid(k, jn);
            v3 = idxGrid(k+1, jn);
            v4 = idxGrid(k+1, j);
            faces(fc+1, :) = [v1, v2, v3];
            faces(fc+2, :) = [v1, v3, v4];
            fc = fc + 2;
        end
    end

    % Root center vertex & sealed root end-cap
    root_ctr = mean(verts(idxGrid(1,:), :), 1);
    tip_ctr  = mean(verts(idxGrid(end,:), :), 1);
    v_root_id = size(verts, 1) + 1;
    v_tip_id  = size(verts, 1) + 2;
    verts = [verts; root_ctr; tip_ctr];

    for j = 1:N_chord_pts
        jn = mod(j, N_chord_pts) + 1;
        faces(fc+1, :) = [v_root_id, idxGrid(1, jn), idxGrid(1, j)];
        faces(fc+2, :) = [v_tip_id,  idxGrid(end, j), idxGrid(end, jn)];
        fc = fc + 2;
    end

    % Export binary STL (fast, compact, watertight for snappyHexMesh)
    stl_name = fullfile(out_dir, sprintf('Design_%03d.stl', i));
    write_binary_stl(stl_name, verts, faces, sprintf('NREL5MW_Design_%03d', i));

    if mod(i, 25) == 0 || i == N_designs
        fprintf('  Exported %3d / %d STL files (%.1f s elapsed)\n', i, N_designs, toc);
    end
end

fprintf('Done! All %d smooth STL files saved in: %s\n', N_designs, out_dir);

%% Helper: Fast Binary STL Writer with Outward Unit Facet Normals
function write_binary_stl(filename, verts, faces, header_text)
    fid = fopen(filename, 'wb');
    if fid == -1
        error('Cannot open %s for writing.', filename);
    end
    hdr = uint8(zeros(1, 80));
    hb  = uint8(header_text);
    hdr(1:min(80, numel(hb))) = hb(1:min(80, numel(hb)));
    fwrite(fid, hdr, 'uint8');

    nF = size(faces, 1);
    fwrite(fid, uint32(nF), 'uint32');

    v1 = verts(faces(:,1), :);
    v2 = verts(faces(:,2), :);
    v3 = verts(faces(:,3), :);

    e1 = v2 - v1;
    e2 = v3 - v1;
    nrm = cross(e1, e2, 2);
    len = sqrt(sum(nrm.^2, 2));
    len(len == 0) = 1;
    nrm = nrm ./ len;

    % Pack 50-byte triangle records: [nx ny nz v1x v1y v1z v2x v2y v2z v3x v3y v3z attr]
    data = single([nrm, v1, v2, v3])';       % [12 x nF]
    for f = 1:nF
        fwrite(fid, data(:,f), 'single');
        fwrite(fid, uint16(0), 'uint16');
    end
    fclose(fid);
end
