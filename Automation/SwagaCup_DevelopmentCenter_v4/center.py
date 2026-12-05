"""SwagaCup Development Center v4.0 Preview: local sequential CLI orchestration."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from datetime import datetime
from bridge import DEFAULT
import agents

from core import *
from team import Runner, recover_lock, recovery_status

def gui(root):
    import tkinter as tk
    from tkinter import ttk, messagebox
    from tkinter.scrolledtext import ScrolledText
    app=tk.Tk();app.title('SwagaCup Development Center v4.0 Preview 1.1');app.geometry('1180x800'); app.minsize(850,580)
    events=queue.Queue();stop=threading.Event();emergency=threading.Event();active=None
    path=tk.StringVar(value=str(root));allow=tk.BooleanVar(value=False); count=tk.StringVar(value='0'); wait_enabled=tk.BooleanVar(value=True); architect=tk.BooleanVar(value=True); timeout=tk.StringVar(value='45'); idle=tk.StringVar(value='12')
    config=Path(root)/'Automation/DevelopmentCenter/ui_config.json'
    try: saved=json.loads(config.read_text(encoding='utf8'))
    except (OSError,ValueError):saved={}
    mode=tk.StringVar(value=saved.get('mode','AUTO'))
    picks={n:tk.BooleanVar(value=n in saved.get('providers',list(agents.SPECS)) and bool(agents.locate(n))) for n in agents.SPECS}
    model_vars={n:tk.StringVar(value=saved.get('models',{}).get(n,agents.DEFAULT_MODELS[n])) for n in ('OpenCode','Kilo')}
    header=ttk.Frame(app,padding=12);header.pack(fill='x');ttk.Label(header,text='SwagaCup • автономная разработка',font=('Segoe UI',16,'bold')).pack(anchor='w');ttk.Entry(header,textvariable=path).pack(fill='x',pady=6)
    tools=ttk.Frame(header);tools.pack(fill='x');
    for i,(n,var) in enumerate(picks.items()): ttk.Checkbutton(tools,text=n+(' ✓' if agents.locate(n) else ' — нет'),variable=var).grid(row=i//5,column=i%5,sticky='w',padx=5)
    options=ttk.Frame(header);options.pack(fill='x')
    for n,var in model_vars.items():
        ttk.Label(options,text=n+' model:').pack(side='left');ttk.Entry(options,textvariable=var,width=32).pack(side='left',padx=3)
    tools=ttk.Frame(header);tools.pack(fill='x')
    ttk.Label(tools,text='Макс. вызовов (0 = непрерывно):').pack(side='left',padx=8);ttk.Entry(tools,textvariable=count,width=5).pack(side='left')
    ttk.Label(tools,text='Тайм-аут мин:').pack(side='left',padx=(15,2));ttk.Entry(tools,textvariable=timeout,width=4).pack(side='left');ttk.Label(tools,text='Без вывода мин:').pack(side='left',padx=(15,2));ttk.Entry(tools,textvariable=idle,width=4).pack(side='left');ttk.Checkbutton(tools,text='Помощники SWARM',variable=architect).pack(side='left',padx=8)
    route=ttk.Frame(header);route.pack(fill='x');ttk.Label(route,text='Режим:').pack(side='left');ttk.Combobox(route,textvariable=mode,values=('AUTO','BEST','SWARM'),state='readonly',width=12).pack(side='left',padx=5);ttk.Label(route,text='AUTO: лучший агент / параллельный анализ сложных задач').pack(side='left')
    ttk.Checkbutton(header,text='Разрешаю выбранным CLI выполнять команды и редактировать файлы без подтверждений (широкий доступ).',variable=allow).pack(anchor='w',pady=4)
    ttk.Checkbutton(header,text='Ждать восстановления доступности агентов (повтор после локального cooldown)',variable=wait_enabled).pack(anchor='w')
    ttk.Label(header,text='Запускай без администратора, если это возможно. Не запускай другие агенты одновременно.').pack(anchor='w')
    ttk.Label(header,text='Новые указания (сохраняются и читаются перед каждым циклом):').pack(anchor='w',pady=(10,0));instructions=ScrolledText(header,height=5,font=('Segoe UI',10));instructions.pack(fill='x')
    try: instructions.insert('1.0',(Path(path.get())/'Automation/DevelopmentCenter/UserInstructions.txt').read_text(encoding='utf-8'))
    except OSError: pass
    def paste_notes():
        try: instructions.insert('insert',app.clipboard_get())
        except tk.TclError: pass
    def paste_event(event=None):
        paste_notes();return 'break'
    instructions.bind('<Shift-Insert>',paste_event)
    instructions.bind('<Control-KeyPress>',lambda event: paste_event(event) if event.keycode==86 else None,add='+')
    def save_notes():
        p=Path(path.get())/'Automation/DevelopmentCenter/UserInstructions.txt';p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix('.tmp');tmp.write_text(instructions.get('1.0','end-1c'),encoding='utf-8');os.replace(tmp,p);events.put('Указания сохранены.')
    buttons=ttk.Frame(header);buttons.pack(fill='x',pady=5); extra=ttk.Frame(header);extra.pack(fill='x',pady=(0,4))
    dashboard=ttk.Frame(app,padding=(12,0));dashboard.pack(fill='x'); summary=tk.StringVar(value='Готов к запуску');ttk.Label(dashboard,textvariable=summary,font=('Segoe UI',11,'bold')).pack(anchor='w'); bar=ttk.Progressbar(dashboard,maximum=len(TASKS));bar.pack(fill='x',pady=3)
    log=ScrolledText(app,font=('Consolas',9),wrap='word',state='disabled');log.pack(fill='both',expand=True,padx=12,pady=(0,12))
    def emit(s):events.put(s)
    def start():
        nonlocal active
        if active and active.is_alive():return
        if not allow.get():messagebox.showwarning('Доступ','Для автономного режима требуется явное согласие.');return
        if not any(v.get() for v in picks.values()):messagebox.showwarning('Агенты','Выбери хотя бы один CLI.');return
        try: n=int(count.get()); tm=int(timeout.get()); im=int(idle.get()); assert 0<=n<=1000 and 5<=tm<=240 and 2<=im<=tm
        except Exception:messagebox.showwarning('Циклы','Вызовы 0–1000, тайм-аут 5–240 мин, без вывода 2–тайм-аут мин.');return
        if not messagebox.askyesno('Запуск','Все выбранные агенты настроены на бесплатную квоту или разрешённые тобой кредиты? Автопополнение отключено? Остальные агенты остановлены, редактор сохранён? CLI получат широкие права и могут передавать код облачным провайдерам. Продолжить?'):return
        save_notes();stop.clear();emergency.clear(); r=Path(path.get());providers=[k for k,v in picks.items() if v.get()]; wait=wait_enabled.get(); models={k:v.get().strip() for k,v in model_vars.items()}; use_arch=architect.get(); route_mode=mode.get()
        write_json(r/'Automation/DevelopmentCenter/ui_config.json',{'providers':providers,'models':models,'mode':route_mode})
        def work():
            try:Runner(r,emit,stop,providers,n,wait,models,use_arch,tm,im,emergency,mode=route_mode).run()
            except Exception as e:emit('STOP: '+str(e))
            finally:events.put(None)
        start_btn.config(state='disabled');active=threading.Thread(target=work,daemon=True);active.start()
    def pause():stop.set();emit('Пауза запрошена после текущего рабочего цикла.')
    def abort():
        if active and active.is_alive() and messagebox.askyesno('Аварийная остановка','Остановить запущенный CLI? Возможна незавершённая запись. Другие процессы и редактор не будут принудительно закрыты. Потребуется проверка состояния перед продолжением.'):
            emergency.set();stop.set();emit('Аварийная остановка запрошена.')
    def recovery():
        if active and active.is_alive():return
        try:
            status=recovery_status(Path(path.get()))
            if status=='active':raise RuntimeError('Старый PID ещё активен. Если это остановленный экземпляр программы, закрой окно и запусти снова.')
            confirmed=status!='manual' or messagebox.askyesno('Восстановление','Закрой все старые CLI, проверь редактор, сохрани или откати незавершённые правки. Подтверждаешь, что никто больше не редактирует мод?')
            if confirmed:emit(recover_lock(Path(path.get()),confirmed))
        except Exception as e:messagebox.showwarning('Восстановление',str(e))
    def open_progress():
        p=Path(path.get())/'Automation/DevelopmentCenter';p.mkdir(parents=True,exist_ok=True)
        if os.name=='nt':os.startfile(str(p))
    def retry_blocked():
        if active and active.is_alive():return
        if recovery_status(Path(path.get()))!='clear':messagebox.showwarning('Блокировка','Сначала восстанови состояние.');return
        p=Path(path.get())/'Automation/DevelopmentCenter/state.json'
        if not p.exists():return
        if not messagebox.askyesno('Повтор','Разблокировать только отложенные задачи и снять локальные задержки? Делай это после устранения причины или восстановления квоты.'):return
        d=json.loads(p.read_text(encoding='utf8'));write_json(p.with_name('state_saved_'+uuid.uuid4().hex[:8]+'.json'),d)
        for rec in d.get('tasks',{}).values():
            if rec.get('status')=='blocked':rec.update(status='partial',attempts=0,no_progress=0);rec.pop('planned_once',None);rec.pop('plan',None)
        d['cooldowns']={};d['provider_errors']={};write_json(p,d);emit('Отложенные задачи доступны для повторной попытки.')
    def reset_queue():
        if active and active.is_alive(): return
        p=Path(path.get())/'Automation/DevelopmentCenter/state.json'
        if (p.parent/'run.lock').exists():
            messagebox.showwarning('Блокировка','Другая сессия или незакрытая блокировка.'); return
        if p.exists() and messagebox.askyesno('Очередь','Сбросить статусы задач и локальные задержки? Архивы и ассеты сохранятся; агент должен пропускать уже доказанную работу. '):
            old=json.loads(p.read_text(encoding='utf-8')); write_json(p.with_name('state_saved_'+uuid.uuid4().hex[:8]+'.json'),old); write_json(p,{'tasks':{},'cooldowns':{}}); emit('Очередь сброшена. История сохранена.')
    start_btn=ttk.Button(buttons,text='Начать / продолжить',command=start);start_btn.pack(side='left');ttk.Button(buttons,text='Пауза после цикла',command=pause).pack(side='left',padx=5);ttk.Button(buttons,text='Сохранить указания',command=save_notes).pack(side='left');ttk.Button(extra,text='Восстановить',command=recovery).pack(side='left',padx=3);ttk.Button(extra,text='Аварийно стоп',command=abort).pack(side='left',padx=3);ttk.Button(extra,text='Повтор отложенных',command=retry_blocked).pack(side='left',padx=3);ttk.Button(buttons,text='Папка прогресса',command=open_progress).pack(side='right');ttk.Button(buttons,text='Вставить',command=paste_notes).pack(side='right')
    tick=[0]
    def poll():
        tick[0]+=1
        if tick[0]%10==0:
            try:
                state=json.loads((Path(path.get())/'Automation/DevelopmentCenter/state.json').read_text(encoding='utf8')); rec=state.get('tasks',{}); done=sum(v.get('status')=='reviewed' for v in rec.values()); blocked=sum(v.get('status')=='blocked' for v in rec.values()); inf=state.get('inflight',{}); bar['value']=done; hold=(Path(path.get())/'Automation/DevelopmentCenter/recovery.json').exists(); running=bool(active and active.is_alive()); label='SAFETY HOLD — требуется восстановление' if hold else 'работает' if running else 'остановлено'; summary.set(f'Проверено агентами: {done}/{len(TASKS)} | Заблокировано: {blocked} | '+label+ (f" | {inf.get('task')} / {inf.get('role')} / {inf.get('agent')}" if inf else ''))
            except (OSError,ValueError,AttributeError):pass
        for _ in range(150):
            try:s=events.get_nowait()
            except queue.Empty:break
            if s is None:start_btn.config(state='normal');continue
            log.config(state='normal');log.insert('end',s+'\n');
            if int(log.index('end-1c').split('.')[0])>6000:log.delete('1.0','1000.0')
            log.see('end');log.config(state='disabled')
        app.after(100,poll)
    def close():
        if active and active.is_alive():pause();messagebox.showinfo('Пауза','Дождись завершения текущего цикла перед закрытием окна.');return
        app.destroy()
    app.protocol('WM_DELETE_WINDOW',close);poll();app.mainloop()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',default=DEFAULT);p.add_argument('--check',action='store_true');a=p.parse_args()
    if a.check:
        subprocess.run([sys.executable,str(HERE/'bridge.py'),'--root',a.root,'status'],check=True)
    else:gui(a.root)
