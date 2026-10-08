function lab_wiener_vad(entrada, saida)
%LAB_WIENER_VAD Filtro de Wiener na STFT com SNR a priori "decision-directed" (Ephraim-Malah).
%   O espectro do ruido e estimado nos quadros que o detectSpeech (Audio Toolbox) marca como
%   nao-fala; ganho minimo de -20 dB para limitar o "ruido musical".
%   lab_wiener_vad('in.wav', 'out.wav')
[x, fs] = audioread(entrada);
x = mean(x, 2);
L = 512; H = 128; win = hann(L, 'periodic');
N0 = numel(x);
x = [zeros(L, 1); x; zeros(L, 1)];   % bordas: sem isso o istft gera picos onde a soma das janelas ~ 0
S = stft(x, fs, 'Window', win, 'OverlapLength', L - H, 'FFTLength', L, 'FrequencyRange', 'onesided');
P = abs(S) .^ 2;
nFr = size(S, 2);

fala = false(size(x));
try
    idx = detectSpeech(x, fs);
    for k = 1:size(idx, 1), fala(idx(k, 1):idx(k, 2)) = true; end
catch
end
centros = min((0:nFr - 1) * H + L / 2 + 1, numel(x));
naoFala = ~fala(centros);
% ruido = quadros de menor energia (10%) dentro da nao-fala; se o VAD achar pouca pausa, usa o sinal todo
e = sum(P, 1);
cand = find(naoFala);
if numel(cand) < 0.2 * nFr, cand = 1:nFr; end   % pouca pausa detectada: costumam ser batidas, nao ruido
[~, o] = sort(e(cand));
ruidoFr = cand(o(1:max(10, round(0.1 * numel(cand)))));
Nn = mean(P(:, ruidoFr), 2) + eps;

alpha = 0.98; Gmin = 0.1;
G = zeros(size(P)); Gprev = ones(size(P, 1), 1); Pprev = P(:, 1);
for t = 1:nFr
    gamma = P(:, t) ./ Nn;
    xi = alpha * (Gprev .^ 2) .* Pprev ./ Nn + (1 - alpha) * max(gamma - 1, 0);
    g = max(xi ./ (1 + xi), Gmin);
    G(:, t) = g; Gprev = g; Pprev = P(:, t);
end
y = istft(S .* G, fs, 'Window', win, 'OverlapLength', L - H, 'FFTLength', L, 'FrequencyRange', 'onesided');
y = real(y(:));
y = [y; zeros(max(0, numel(x) - numel(y)), 1)];
y = y(L + 1:L + N0);
audiowrite(saida, y / max(1, max(abs(y))), fs);
end
