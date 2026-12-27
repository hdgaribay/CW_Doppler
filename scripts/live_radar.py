import queue,threading
import numpy as np
from radar import config,dsp,pluto_io
import pyqtgraph as pg
import signal

N_COLS = 300
FS_OUT = config.fs/config.decim
F_LIM = 100

class LiveProcessor:
    """Turn a stream of raw RX buffers into spectra and velocities, frame by frame."""

    def __init__(self, fc):
        """fc: carrier in Hz (settings["rx_lo"]), used to convert Doppler to m/s."""
        self.fc = fc
        self.n0 = 0
        self.dec = dsp.StreamDecimator()
        self.y = np.zeros(0,complex)
        self.start = 0
    def process(self, x):
        """Process one raw buffer. Returns a list of (t, P_db, v), one per finished frame."""
        base = dsp.mixdown(x, config.fs, config.f_tone, n0=self.n0)
        self.n0 += len(x)
        self.y = np.concatenate([self.y, self.dec.process(base)])
        rows = []
        while len(self.y) >= config.N_fft:
            frame = dsp.remove_clutter(self.y[:config.N_fft], "mean")
            f, P_db = dsp.spectrum_db(frame, FS_OUT)
            f_d = dsp.detect_doppler(f, P_db)
            t = (self.start + config.N_fft / 2) / FS_OUT
            rows.append((t, P_db, dsp.doppler_to_velocity(f_d, self.fc)))
            self.y = self.y[config.hop:]
            self.start += config.hop
        return rows

def read_loop(sdr, buffers, stop, status, n_flush=3):
    """Reader thread: put RX buffers in the queue until stop is set.

    status["dropped"] counts buffers thrown away because the queue was full;
    status["error"] holds the exception if rx() fails.
    """
    try:
        for _ in range(n_flush):
            sdr.rx()
        while not stop.is_set():
            x = sdr.rx()
            try:
                buffers.put_nowait(x)
            except queue.Full:
                status["dropped"] += 1
    except Exception as e:
        status["error"] = e    


class LiveWindow:
    """Live display: velocity readout, spectrum, spectrogram and velocity trace."""

    def __init__(self):
        """Create the window with empty plots."""
        f = np.fft.fftshift(np.fft.fftfreq(config.N_fft, d=1 / FS_OUT)) 
        self.band = np.abs(f) <= F_LIM 
        self.f = f[self.band]
        self.S = np.full((N_COLS, len(self.f)), -70.0)
        self.v = np.full(N_COLS, np.nan)
        self.t = (np.arange(N_COLS) - N_COLS + 1) * config.hop / FS_OUT
        self.win = pg.GraphicsLayoutWidget(show=True, title="Live Doppler radar")
        self.label = self.win.addLabel("no target", row=0, col=0, size="24pt")
        p1 = self.win.addPlot(row=1, col=0, labels={"left": "dB re 1 count", "bottom": "Doppler (Hz)"})
        p1.setYRange(-70, 10)
        self.curve = p1.plot(pen="y")
        p2 = self.win.addPlot(row=2, col=0, labels={"left": "Doppler (Hz)"})
        self.img = pg.ImageItem()
        self.img.setColorMap(pg.colormap.get("viridis"))
        p2.addItem(self.img)
        self.img.setImage(self.S, levels=(-70, -10))
        self.img.setRect(self.t[0], -F_LIM, -self.t[0], 2 * F_LIM)
        p3 = self.win.addPlot(row=3, col=0, labels={"left": "Velocity (m/s)", "bottom": "Time (s)"})
        p3.setYRange(-4, 4)
        p3.setXRange(self.t[0], 0)
        self.dots = p3.plot(pen=None, symbol="o", symbolSize=4)
        p2.setXLink(p3)

    def add_rows(self, rows):
        """Add finished frames (from LiveProcessor.process) and redraw once."""
        if not rows:
            return
        for t, P_db, v in rows:
            self.S = np.roll(self.S, -1, axis=0)
            self.S[-1] = P_db[self.band]
            self.v = np.roll(self.v, -1)
            self.v[-1] = v
            self.curve.setData(self.f, self.S[-1]), self.img.setImage(self.S, levels=(-70, -10))
            ok = ~np.isnan(self.v)
            self.dots.setData(self.t[ok], self.v[ok])
            if np.isnan(v): 
                self.label.setText("no target")
            else: 
                self.label.setText(f"{v:+.2f} m/s")


def main():
    input("Antennas ON, laptop Wi-Fi/BT off? Press Enter to transmit...")
    sdr = pluto_io.connect() 
    settings = pluto_io.configure(sdr, rx_gain_db=40)
    app = pg.mkQApp()
    window = LiveWindow()
    proc = LiveProcessor(settings["rx_lo"])
    buffers = queue.Queue(maxsize=10)
    stop = threading.Event()
    status = {"dropped": 0, "error": None}
    def update():
        try:
            rows = []
            while not buffers.empty():
                rows += proc.process(buffers.get_nowait())
            window.add_rows(rows)
        except Exception as e:
            status['error'] = e
        if status['error'] is not None:
            app.quit()
    timer = pg.QtCore.QTimer()
    timer.timeout.connect(update)
    timer.start(20)
    signal.signal(signal.SIGINT, lambda *args: app.quit())
    reader = threading.Thread(target=read_loop, args=(sdr, buffers, stop, status), daemon=True)
    try:
        pluto_io.start_tone(sdr)
        reader.start()
        app.exec()
    finally:
        stop.set()
        if reader.is_alive():
            reader.join(timeout=5)
        pluto_io.stop_tx(sdr)
    print(f"Stopped. Buffers dropped: {status['dropped']}, error: {status['error']}")

if __name__ == "__main__":
    main()
    