"""Generate fictional demonstration data without reading industrial files."""
from pathlib import Path
import csv
from datetime import datetime, timedelta
import random
ROOT = Path(__file__).resolve().parent
OUT = ROOT / '01_Raw_Data'
SEED = 817203
FLAGS = [f'{p}_{q}' for p in ('A','A1','A2','B','B1','B2','C','C1','C2') for q in ('OK','NOK')]
def stamp(t):
    return [t.strftime('%Y/%m/%d'), t.strftime('%H:%M:%S')]
def write(path, header, rows):
    with path.open('x', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter=';'); w.writerow(header); w.writerows(rows)
def generate():
    if list(OUT.rglob('*.csv')):
        raise FileExistsError('Existing CSV files; use an empty demonstration folder.')
    rng = random.Random(SEED)
    for i in range(1,5):
        folder = OUT / f'M{i:02d}'; folder.mkdir(parents=True, exist_ok=True)
        for month in range(3,9):
            if (i,month) in {(4,4),(3,8)}: continue
            states, parts, alarms = [], [], []
            def state(t, s): states.append([*stamp(t), s])
            def event(t, zero=False):
                row = dict.fromkeys(FLAGS,0)
                if not zero:
                    row['A_NOK' if rng.random()<0.035 else 'A_OK'] = 1
                    if rng.random()<0.45: row['B_NOK' if rng.random()<0.035 else 'B_OK'] = 1
                parts.append([*stamp(t), *(row[f] for f in FLAGS)])
            days = range(15,25) if month<6 else range(1,15)
            for day in days:
                t = datetime(2026,month,day,7,30) + timedelta(minutes=3*i)
                state(t,'WARMUP'); t += timedelta(minutes=12+i)
                for block in range(2):
                    state(t,'MACHINING')
                    if block == 0 and day==days.start: state(t,'MACHINING')
                    for j in range(43 + i*2 + day%4):
                        nominal = [0,161,146,174,157][i] + (6 if month>=6 and i==1 else 0)
                        t += timedelta(seconds=nominal+rng.randint(-9,9))
                        event(t,zero=(i==2 and block==1 and 9<=j<25))
                    if block != 0: t += timedelta(seconds=20)
                    state(t,'BLOCKED'); t += timedelta(seconds=[45,95,185,360][day%4])
                    state(t,'STARVED'); t += timedelta(seconds=35+20*i)
                    state(t,'FAULTED'); start=t; t += timedelta(minutes=8+2*i+day%3)
                    alarms.append([str(910000+i),'1',*stamp(start),*stamp(t),*stamp(t+timedelta(seconds=30))])
                    state(t,'STANDBY'); t += timedelta(seconds=45+i*20)
                    state(t,'BLOCKEDBYQC'); t += timedelta(minutes=3+i)
                    if block==0 and day==days.start:
                        state(t,'STARVED'); t += timedelta(seconds=45)
                    state(t,'STANDBY'); t += timedelta(seconds=55)
                    if day==days.start and block==0: event(t-timedelta(seconds=10))
                state(t,'STANDBY')
            state(t+timedelta(minutes=30),'FAULTED')
            alarms.append(['invalid','row'])
            prefix=f'2026_{month:02d}'
            write(folder/f'{prefix}_machine_state.csv',['DATE','TIME','EVENT'],states)
            write(folder/f'{prefix}_part_counter.csv',['DATE','TIME',*FLAGS],parts)
            write(folder/f'{prefix}_alarm_record.csv',['PLC ALARM','ID','DATE(FAULT_START)','TIME(FAULT_START)','DATE(FAULT_GONE)','TIME(FAULT_GONE)','DATE(MACHINE_IN_CYCLE)','TIME(MACHINE_IN_CYCLE)'],alarms)
    print(f'Generated {len(list(OUT.rglob("*.csv")))} fictional CSV files (seed {SEED}).')
if __name__ == '__main__': generate()
