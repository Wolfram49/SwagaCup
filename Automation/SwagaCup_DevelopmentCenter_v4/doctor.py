"""CLI installation/help check; no prompts sent to models and no login/installation."""
import agents
for name in agents.SPECS:
    exe=agents.locate(name)
    if not exe:
        print(f'{name}: NOT INSTALLED / PATH',flush=True);continue
    try:
        ok,status=agents.check_detail(name,exe)
    except Exception as e:status='CHECK FAILED: '+str(e)
    print(f'{name}: {status} | {exe}',flush=True)
print('Account/model/quota/billing and actual SDK functionality NOT tested.',flush=True)
