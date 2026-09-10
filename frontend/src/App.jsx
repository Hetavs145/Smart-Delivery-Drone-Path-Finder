import React, { useState, useEffect, useRef, useMemo, useCallback } from 'react';
import {
  Navigation,
  BatteryCharging,
  Radio,
  Play,
  RotateCcw,
  Crosshair,
  Activity,
  Cpu,
  Loader2,
  AlertTriangle,
} from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8080';

// Real depot/dropoff coordinates (Bengaluru, India) - about 3.5km apart.
const HUB = { lat: 12.9716, lon: 77.5946, label: 'HUB-ALPHA (Depot)' };
const TARGET = { lat: 12.995, lon: 77.61, label: 'CLIENT-BRAVO (Dropoff)' };

// Real no-fly zones sent to the backend's obstacle-avoidance pathfinder
// (radius in kilometers - see backend/src/algorithms/pathfinding.js).
const OBSTACLES = [
  { lat: 12.983, lon: 77.602, radius: 0.5, label: 'NFZ-01: Radar Geofence' },
  { lat: 12.9885, lon: 77.6065, radius: 0.3, label: 'NFZ-02: Telecom Mast' },
];

const CANVAS_W = 800;
const CANVAS_H = 500;
const PADDING = 70;

// Assumed battery capacity for translating the backend's real energy-cost
// estimate (Wh) into a percentage drain over the mission.
const BATTERY_CAPACITY_WH = 99;

function buildProjector(points) {
  const lats = points.map((p) => p.lat);
  const lons = points.map((p) => p.lon);
  const minLat = Math.min(...lats);
  const maxLat = Math.max(...lats);
  const minLon = Math.min(...lons);
  const maxLon = Math.max(...lons);
  const latSpan = Math.max(maxLat - minLat, 1e-6);
  const lonSpan = Math.max(maxLon - minLon, 1e-6);

  return (lat, lon) => ({
    x: PADDING + ((lon - minLon) / lonSpan) * (CANVAS_W - PADDING * 2),
    // Screen y grows downward; latitude grows northward - flip it.
    y: CANVAS_H - PADDING - ((lat - minLat) / latSpan) * (CANVAS_H - PADDING * 2),
  });
}

async function planRoute(algorithm) {
  const res = await fetch(`${API_BASE}/api/flight/plan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      start_lat: HUB.lat,
      start_lon: HUB.lon,
      end_lat: TARGET.lat,
      end_lon: TARGET.lon,
      algorithm,
      obstacles: OBSTACLES,
    }),
  });
  if (!res.ok) throw new Error(`Server returned ${res.status}`);
  const data = await res.json();
  if (!data.success) throw new Error(data.error_message || data.error || 'Path planning failed');
  return data;
}

export default function App() {
  const canvasRef = useRef(null);
  const [algorithm, setAlgorithm] = useState('astar'); // 'astar' | 'dijkstra' | 'both'
  const [missionStatus, setMissionStatus] = useState('idle'); // 'idle' | 'in_flight' | 'completed'
  const [droneProgress, setDroneProgress] = useState(0);
  const [dronePos, setDronePos] = useState(null);
  const [telemetry, setTelemetry] = useState({ altitude: 50, speed: 0, battery: 100, pitch: 0, roll: 0 });

  const [planState, setPlanState] = useState('loading'); // 'loading' | 'ready' | 'error'
  const [planError, setPlanError] = useState('');
  const [astarResult, setAstarResult] = useState(null);
  const [dijkstraResult, setDijkstraResult] = useState(null);

  const loadPlans = useCallback(() => {
    setPlanState('loading');
    setPlanError('');
    Promise.all([planRoute('A*'), planRoute('Dijkstra')])
      .then(([astar, dijkstra]) => {
        setAstarResult(astar);
        setDijkstraResult(dijkstra);
        setPlanState('ready');
      })
      .catch((err) => {
        setPlanError(err.message || 'Could not reach the flight planning server.');
        setPlanState('error');
      });
  }, []);

  useEffect(() => {
    loadPlans();
  }, [loadPlans]);

  const project = useMemo(() => {
    const points = [HUB, TARGET, ...OBSTACLES];
    if (astarResult?.waypoints) points.push(...astarResult.waypoints.map((w) => ({ lat: w.latitude, lon: w.longitude })));
    if (dijkstraResult?.waypoints) points.push(...dijkstraResult.waypoints.map((w) => ({ lat: w.latitude, lon: w.longitude })));
    return buildProjector(points);
  }, [astarResult, dijkstraResult]);

  const activeResult = algorithm === 'dijkstra' ? dijkstraResult : astarResult;

  // Animation loop: flies along the REAL computed waypoints, deriving
  // telemetry from the mission's real distance/time/energy rather than
  // arbitrary noise.
  useEffect(() => {
    if (missionStatus !== 'in_flight' || !activeResult) return;
    const path = activeResult.waypoints;
    const totalPoints = path.length;
    const totalDistanceM = activeResult.total_distance * 1000;
    const totalTimeS = activeResult.total_time;
    const avgSpeed = totalDistanceM / Math.max(totalTimeS, 1);

    const interval = setInterval(() => {
      setDroneProgress((prev) => {
        if (prev >= 1) {
          setMissionStatus('completed');
          clearInterval(interval);
          return 1;
        }
        const next = Math.min(1, prev + 0.004);
        const segFloat = next * (totalPoints - 1);
        const segIndex = Math.min(totalPoints - 2, Math.floor(segFloat));
        const segProgress = segFloat - segIndex;
        const p1 = path[segIndex];
        const p2 = path[segIndex + 1] || p1;

        const lat = p1.latitude + (p2.latitude - p1.latitude) * segProgress;
        const lon = p1.longitude + (p2.longitude - p1.longitude) * segProgress;
        const { x, y } = project(lat, lon);
        const heading = (Math.atan2(p2.longitude - p1.longitude, p2.latitude - p1.latitude) * 180) / Math.PI;

        const energyUsedWh = activeResult.total_energy * next;

        setTelemetry({
          altitude: 50 + Math.sin(next * Math.PI * 4) * 1.5,
          speed: avgSpeed,
          battery: Math.max(1, Math.round(100 - (energyUsedWh / BATTERY_CAPACITY_WH) * 100)),
          pitch: Number((Math.sin(next * 30) * 2.1).toFixed(1)),
          roll: Number((Math.cos(next * 25) * 3.4).toFixed(1)),
        });
        setDronePos({ x, y, heading });

        return next;
      });
    }, 30);

    return () => clearInterval(interval);
  }, [missionStatus, activeResult, project]);

  // Canvas drawing
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    ctx.fillStyle = '#080E18';
    ctx.fillRect(0, 0, CANVAS_W, CANVAS_H);

    ctx.strokeStyle = 'rgba(56, 189, 248, 0.08)';
    ctx.lineWidth = 1;
    for (let x = 0; x < CANVAS_W; x += 40) {
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, CANVAS_H); ctx.stroke();
    }
    for (let y = 0; y < CANVAS_H; y += 40) {
      ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(CANVAS_W, y); ctx.stroke();
    }

    // Real no-fly zones sent to the pathfinder
    OBSTACLES.forEach((obs) => {
      const { x, y } = project(obs.lat, obs.lon);
      // radius is in km; project() scale factor derived from lon span - approximate for display
      const r = Math.max(30, (obs.radius / 3.5) * (CANVAS_W - PADDING * 2));
      ctx.fillStyle = 'rgba(239, 68, 68, 0.12)';
      ctx.strokeStyle = 'rgba(239, 68, 68, 0.6)';
      ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#F87171';
      ctx.font = '10px JetBrains Mono, monospace';
      ctx.textAlign = 'center';
      ctx.fillText(obs.label, x, y - r - 6);
      ctx.textAlign = 'left';
    });

    const drawPath = (result, color, dashed) => {
      if (!result?.waypoints?.length) return;
      ctx.strokeStyle = color;
      ctx.lineWidth = dashed ? 2.5 : 3;
      if (dashed) ctx.setLineDash([6, 4]);
      ctx.beginPath();
      result.waypoints.forEach((w, idx) => {
        const { x, y } = project(w.latitude, w.longitude);
        if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.stroke();
      ctx.setLineDash([]);
    };

    if (algorithm === 'dijkstra' || algorithm === 'both') drawPath(dijkstraResult, 'rgba(245, 158, 11, 0.8)', true);
    if (algorithm === 'astar' || algorithm === 'both') drawPath(astarResult, '#00F0FF', false);

    // Start / target markers
    const start = project(HUB.lat, HUB.lon);
    const end = project(TARGET.lat, TARGET.lon);
    [[start, '#10B981', HUB.label, 14], [end, '#38BDF8', TARGET.label, -180]].forEach(([pt, color, label, dx]) => {
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(pt.x, pt.y, 8, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = '#FFFFFF'; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = color;
      ctx.font = 'bold 11px JetBrains Mono, monospace';
      ctx.fillText(label, pt.x + dx, pt.y + 4);
    });

    // Drone marker
    const pos = dronePos || start;
    ctx.save();
    ctx.translate(pos.x, pos.y);
    ctx.rotate(((pos.heading || 0) - 90) * Math.PI / 180);
    ctx.fillStyle = '#FFFFFF';
    ctx.strokeStyle = '#00F0FF';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(0, 0, 7, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(-12, -12); ctx.lineTo(12, 12);
    ctx.moveTo(-12, 12); ctx.lineTo(12, -12);
    ctx.stroke();
    ctx.fillStyle = 'rgba(0, 240, 255, 0.6)';
    [[-12, -12], [12, -12], [-12, 12], [12, 12]].forEach(([rx, ry]) => {
      ctx.beginPath(); ctx.arc(rx, ry, 5, 0, Math.PI * 2); ctx.fill();
    });
    ctx.restore();
  }, [dronePos, algorithm, astarResult, dijkstraResult, project]);

  const handleStartMission = () => {
    if (missionStatus === 'in_flight' || !activeResult) return;
    setMissionStatus('in_flight');
    setDroneProgress(0);
  };

  const handleResetMission = () => {
    setMissionStatus('idle');
    setDroneProgress(0);
    setDronePos(null);
    setTelemetry({ altitude: 50, speed: 0, battery: 100, pitch: 0, roll: 0 });
  };

  const fmtMeters = (km) => `${Math.round(km * 1000).toLocaleString()} meters`;

  return (
    <div className="min-h-screen bg-[#070C14] text-gray-100 font-sans selection:bg-cyan-400 selection:text-black">
      <header className="border-b border-white/10 bg-[#0B1220]/90 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-cyan-500/10 border border-cyan-500/30 flex items-center justify-center text-cyan-400">
              <Navigation className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-bold text-white tracking-tight text-lg">AERO-NAV</span>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-cyan-400/10 text-cyan-400 border border-cyan-400/20">
                  Live A*/Dijkstra Solver
                </span>
              </div>
              <p className="text-xs text-gray-400 font-mono hidden sm:block">
                Real Haversine-based obstacle-avoiding route planning
              </p>
            </div>
          </div>
          <div className="flex items-center gap-4 text-xs font-mono">
            <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-carbon-800 border border-white/5">
              <span className={`w-2 h-2 rounded-full ${missionStatus === 'in_flight' ? 'bg-cyan-400 animate-pulse' : 'bg-emerald-400'}`} />
              <span className="text-gray-300 uppercase">{missionStatus.replace('_', ' ')}</span>
            </div>
            <div className="hidden md:flex items-center gap-2 text-gray-400">
              <Radio className="w-3.5 h-3.5 text-emerald-400" />
              <span>Backend: {planState === 'ready' ? 'Connected' : planState === 'loading' ? 'Connecting...' : 'Offline'}</span>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
        {planState === 'error' && (
          <div className="p-4 rounded-2xl bg-red-950/40 border border-red-800 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3 text-red-300 text-sm font-mono">
              <AlertTriangle className="w-5 h-5" />
              <span>{planError}. The route-planning backend may be waking up from sleep.</span>
            </div>
            <button onClick={loadPlans} className="px-4 py-2 rounded-lg bg-red-500/20 border border-red-500/40 text-red-200 text-xs font-mono hover:bg-red-500/30">
              Retry
            </button>
          </div>
        )}

        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 p-4 rounded-2xl bg-[#0E1726] border border-white/10">
          <div className="flex items-center gap-3">
            <span className="text-xs font-mono uppercase tracking-widest text-gray-400">Navigation Solver:</span>
            <div className="inline-flex rounded-xl bg-[#070C14] p-1 border border-white/10 font-mono text-xs">
              <button onClick={() => setAlgorithm('astar')} className={`px-3 py-1.5 rounded-lg transition-colors ${algorithm === 'astar' ? 'bg-cyan-400 text-black font-bold' : 'text-gray-400 hover:text-white'}`}>A* (Euclidean Guided)</button>
              <button onClick={() => setAlgorithm('dijkstra')} className={`px-3 py-1.5 rounded-lg transition-colors ${algorithm === 'dijkstra' ? 'bg-amber-400 text-black font-bold' : 'text-gray-400 hover:text-white'}`}>Dijkstra (Uniform Cost)</button>
              <button onClick={() => setAlgorithm('both')} className={`px-3 py-1.5 rounded-lg transition-colors ${algorithm === 'both' ? 'bg-white text-black font-bold' : 'text-gray-400 hover:text-white'}`}>Compare Both</button>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={handleStartMission}
              disabled={missionStatus === 'in_flight' || planState !== 'ready'}
              className={`px-5 py-2.5 rounded-xl font-medium text-xs font-mono uppercase tracking-wider flex items-center gap-2 transition-all ${missionStatus === 'in_flight' || planState !== 'ready' ? 'bg-gray-800 text-gray-500 cursor-not-allowed' : 'bg-cyan-400 text-black hover:bg-cyan-300 font-bold shadow-lg shadow-cyan-500/20'}`}
            >
              <Play className="w-3.5 h-3.5 fill-current" />
              <span>Engage Autonomous Flight</span>
            </button>
            <button onClick={handleResetMission} className="px-4 py-2.5 rounded-xl font-mono text-xs text-gray-300 bg-[#070C14] hover:bg-gray-800 border border-white/10 transition-colors flex items-center gap-2">
              <RotateCcw className="w-3.5 h-3.5" />
              <span>Return to Base (RTL)</span>
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-8 rounded-2xl bg-[#0E1726] border border-white/10 p-4 flex flex-col">
            <div className="flex items-center justify-between mb-3 text-xs font-mono">
              <span className="text-gray-400 flex items-center gap-2">
                <Crosshair className="w-4 h-4 text-cyan-400" />
                Airspace Map (real GPS coordinates, projected)
              </span>
              <div className="flex items-center gap-4 text-gray-400">
                <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-full bg-cyan-400" /><span>A* Route</span></span>
                <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-full bg-amber-400" /><span>Dijkstra Route</span></span>
                <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded bg-red-500/40 border border-red-500" /><span>No-Fly Zone</span></span>
              </div>
            </div>

            <div className="relative rounded-xl overflow-hidden border border-white/10 bg-[#080E18]">
              {planState === 'loading' && (
                <div className="absolute inset-0 flex items-center justify-center gap-2 text-gray-400 text-sm font-mono bg-[#080E18]/80 z-10">
                  <Loader2 className="w-4 h-4 animate-spin" /> Computing real route from live backend...
                </div>
              )}
              <canvas ref={canvasRef} width={CANVAS_W} height={CANVAS_H} className="w-full h-auto block" />
            </div>

            <div className="mt-4 pt-3 border-t border-white/10 flex items-center justify-between text-xs font-mono text-gray-400">
              <span>Flight Progress: {(droneProgress * 100).toFixed(0)}%</span>
              <div className="w-64 bg-[#070C14] h-2 rounded-full overflow-hidden border border-white/10">
                <div className="bg-cyan-400 h-full transition-all duration-150" style={{ width: `${droneProgress * 100}%` }} />
              </div>
              <span>Waypoints: {activeResult ? Math.floor(droneProgress * (activeResult.waypoints.length - 1)) : 0} / {activeResult ? activeResult.waypoints.length - 1 : 0}</span>
            </div>
          </div>

          <div className="lg:col-span-4 space-y-4">
            <div className="rounded-2xl bg-[#0E1726] border border-white/10 p-5 space-y-4 font-mono">
              <div className="flex items-center justify-between border-b border-white/10 pb-3">
                <span className="text-xs uppercase tracking-wider text-cyan-400 font-bold flex items-center gap-2">
                  <Activity className="w-4 h-4" /> Flight Telemetry
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3 rounded-xl bg-[#070C14] border border-white/5">
                  <span className="text-gray-500 block text-[11px]">Altitude (AGL)</span>
                  <span className="text-xl font-bold text-white">{telemetry.altitude.toFixed(1)} m</span>
                </div>
                <div className="p-3 rounded-xl bg-[#070C14] border border-white/5">
                  <span className="text-gray-500 block text-[11px]">Ground Speed</span>
                  <span className="text-xl font-bold text-white">{telemetry.speed.toFixed(1)} m/s</span>
                  <span className="text-[10px] text-gray-400 block mt-0.5">~{(telemetry.speed * 3.6).toFixed(0)} km/h</span>
                </div>
                <div className="p-3 rounded-xl bg-[#070C14] border border-white/5">
                  <span className="text-gray-500 block text-[11px] flex items-center gap-1"><BatteryCharging className="w-3 h-3" /> Battery</span>
                  <span className={`text-xl font-bold ${telemetry.battery > 30 ? 'text-emerald-400' : 'text-amber-400'}`}>{telemetry.battery}%</span>
                </div>
                <div className="p-3 rounded-xl bg-[#070C14] border border-white/5">
                  <span className="text-gray-500 block text-[11px]">Heading</span>
                  <span className="text-xl font-bold text-white">{(dronePos?.heading ?? 0).toFixed(0)}°</span>
                </div>
              </div>
            </div>

            <div className="rounded-2xl bg-[#0E1726] border border-white/10 p-5 space-y-3 font-mono text-xs">
              <span className="text-xs uppercase tracking-wider text-amber-400 font-bold flex items-center gap-2">
                <Cpu className="w-4 h-4" /> Real Algorithm Performance
              </span>
              {planState !== 'ready' ? (
                <p className="text-gray-500">Waiting for the backend to compute both routes...</p>
              ) : (
                <div className="space-y-2 pt-2">
                  <div className="flex justify-between p-2 rounded-lg bg-[#070C14]"><span className="text-gray-400">A* Computation Time</span><span className="text-cyan-400 font-bold">{astarResult.computation_time} ms</span></div>
                  <div className="flex justify-between p-2 rounded-lg bg-[#070C14]"><span className="text-gray-400">Dijkstra Computation Time</span><span className="text-amber-400 font-bold">{dijkstraResult.computation_time} ms</span></div>
                  <div className="flex justify-between p-2 rounded-lg bg-[#070C14]"><span className="text-gray-400">A* Nodes Explored</span><span className="text-cyan-400 font-bold">{astarResult.nodes_explored.toLocaleString()}</span></div>
                  <div className="flex justify-between p-2 rounded-lg bg-[#070C14]"><span className="text-gray-400">Dijkstra Nodes Explored</span><span className="text-amber-400 font-bold">{dijkstraResult.nodes_explored.toLocaleString()}</span></div>
                  <div className="flex justify-between p-2 rounded-lg bg-[#070C14]"><span className="text-gray-400">A* Path Distance</span><span className="text-cyan-400 font-bold">{fmtMeters(astarResult.total_distance)}</span></div>
                  <div className="flex justify-between p-2 rounded-lg bg-[#070C14]"><span className="text-gray-400">Dijkstra Path Distance</span><span className="text-amber-400 font-bold">{fmtMeters(dijkstraResult.total_distance)}</span></div>
                  <div className="flex justify-between p-2 rounded-lg bg-[#070C14]"><span className="text-gray-400">Est. Energy (A*)</span><span className="text-emerald-400 font-bold">{astarResult.total_energy.toFixed(1)} Wh</span></div>
                </div>
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
