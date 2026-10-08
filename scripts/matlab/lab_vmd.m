function lab_vmd(entrada, saida, nModos, fMin, fMax)
%LAB_VMD Decomposicao Variacional de Modos (VMD) por quadros de 0,5 s com sobreposicao de 50%.
%   Cada quadro e quebrado em NMODOS componentes de banda estreita; so os modos com frequencia
%   central entre FMIN e FMAX (faixa da voz) sao somados de volta (reconstrucao por overlap-add).
%   lab_vmd('in.wav', 'out.wav')            % 6 modos, 80-4000 Hz
if nargin < 3, nModos = 6; end
if nargin < 4, fMin = 80; end
if nargin < 5, fMax = 4000; end
[x, fs] = audioread(entrada);
x = mean(x, 2);
N = numel(x);
L = round(0.5 * fs); H = L / 2;
w = hann(L, 'periodic');
xp = [zeros(L, 1); x; zeros(L, 1)];
y = zeros(size(xp)); ws = zeros(size(xp));
for ini = 1:H:(numel(xp) - L + 1)
    idx = ini:(ini + L - 1);
    seg = xp(idx) .* w;
    ws(idx) = ws(idx) + w .^ 2;
    if rms(seg) < 1e-5, continue; end
    [imf, ~, info] = vmd(seg, 'NumIMFs', nModos);
    fc = info.CentralFrequencies * fs;   % CentralFrequencies em ciclos/amostra
    manter = fc >= fMin & fc <= fMax;
    y(idx) = y(idx) + sum(imf(:, manter), 2) .* w;
end
y = y ./ max(ws, 1e-3);
y = y(L + 1:L + N);
audiowrite(saida, y / max(1, max(abs(y))), fs);
end
