function lab_octave_wavelet(entrada, saida, J)
  % LAB_OCTAVE_WAVELET Denoising wavelet com LTFAT: fwt sym8 em J niveis, limiar BayesShrink
  % suave por sub-banda de detalhe (sigma do ruido pela mediana da sub-banda mais fina).
  if nargin < 3, J = 6; end
  pkg load ltfat
  [x, fs] = audioread(entrada);
  x = mean(x, 2);
  c = fwt(x, 'sym8', J, 'cell');                % c{1}=aproximacao, c{2..J+1}=detalhes
  sigma = median(abs(c{end})) / 0.6745;
  for k = 2:numel(c)
    v = var(c{k});
    T = sigma ^ 2 / sqrt(max(v - sigma ^ 2, eps));
    c{k} = sign(c{k}) .* max(abs(c{k}) - T, 0);
  end
  y = ifwt(c, 'sym8', J, numel(x));
  y = real(y(:));
  audiowrite(saida, y / max(1, max(abs(y))), fs);
end
