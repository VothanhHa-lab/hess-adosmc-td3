function t = noise_time(n, Ts)
% Time stamps shifted by half a period so that From Workspace (zero-order hold) always returns sample k.
t = ((0:n-1)' - 0.5) * Ts;
t(1) = 0;
end
