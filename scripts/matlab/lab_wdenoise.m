function lab_wdenoise(entrada, saida, nivel)
%LAB_WDENOISE Denoising por wavelet (Wavelet Toolbox): decompoe em NIVEL escalas com
%   sym8, estima o ruido por nivel e aplica limiar Bayesiano suave; reconstroi o sinal.
%   lab_wdenoise('in.wav', 'out.wav')
if nargin < 3, nivel = 8; end
[x, fs] = audioread(entrada);
x = mean(x, 2);
y = wdenoise(x, nivel, 'Wavelet', 'sym8', 'DenoisingMethod', 'Bayes', ...
    'ThresholdRule', 'Soft', 'NoiseEstimate', 'LevelDependent');
audiowrite(saida, y / max(1, max(abs(y))), fs);
end
