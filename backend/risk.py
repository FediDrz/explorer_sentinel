def assess(d):
    rules=[]
    def add(condition, severity, reason):
        if condition: rules.append({'severity':severity,'reason':reason})
    add(d['temp']>=43 and d['water']<40, 'critical', 'Combined heat and low water reserves')
    add(d['temp']>=40, 'warning', 'High ambient temperature')
    add(d['water']<=10, 'critical', 'Water reserves critically low')
    add(d['water']<35, 'warning', 'Water reserves declining')
    add(d['heart']>=115, 'warning', 'Elevated simulated heart rate')
    add(d['inactivity']>=20, 'critical', 'Unexpected inactivity: check responsiveness')
    add(d['battery']<=10, 'warning', 'Equipment battery critically low')
    add(d['hazard'], 'critical', 'Environmental hazard detected')
    return {'level':'critical' if any(r['severity']=='critical' for r in rules) else 'warning' if rules else 'normal','reasons':[r['reason'] for r in rules]}
