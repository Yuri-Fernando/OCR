function lab_octave_wiener(entrada, saida)
  % LAB_OCTAVE_WIENER Wiener "decision-directed" com STFT implementada a mao (so Octave core).
  % Ruido estimado nos 10% de quadros de menor energia. Ganho minimo -20 dB.
  [x, fs] = audioread(entrada);
  x = mean(x, 2);
  L = 512; H = 128;
  w = 0.5 - 0.5 * cos(2 * pi * (0:L-1)' / L);
  N = numel(x);
  xp = [zeros(L, 1); x; zeros(L, 1)];
  nFr = floor((numel(xp) - L) / H) + 1;
  idx = (0:L-1)' + (0:nFr-1) * H + 1;          % matriz L x nFr de indices
  Q = xp(idx) .* w;
  X = fft(Q);
  S = X(1:L/2+1, :);
  P = abs(S) .^ 2;
  [~, o] = sort(sum(P, 1));
  Nn = mean(P(:, o(1:max(10, round(0.1 * nFr)))), 2) + eps;

  alpha = 0.98; Gmin = 0.1;
  G = zeros(size(P)); Gprev = ones(L/2+1, 1); Pprev = P(:, 1);
  for t = 1:nFr
    gam = P(:, t) ./ Nn;
    xi = alpha * (Gprev .^ 2) .* Pprev ./ Nn + (1 - alpha) * max(gam - 1, 0);
    g = max(xi ./ (1 + xi), Gmin);
    G(:, t) = g; Gprev = g; Pprev = P(:, t);
  end
  Y = S .* G;
  Yf = [Y; conj(Y(end-1:-1:2, :))];
  q = real(ifft(Yf)) .* w;
  y = accumarray(idx(:), q(:), [numel(xp), 1]);
  ws = accumarray(idx(:), repmat(w .^ 2, nFr, 1), [numel(xp), 1]);
  y = y ./ max(ws, 1e-3);
  y = y(L+1:L+N);
  audiowrite(saida, y / max(1, max(abs(y))), fs);
end
