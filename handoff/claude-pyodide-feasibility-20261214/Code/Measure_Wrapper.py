import resource,subprocess,sys,time
t=time.time()
p=subprocess.run(sys.argv[1:],stdout=open('/tmp/perf.log','w'),stderr=subprocess.STDOUT)
print('exit',p.returncode,'wall_s',round(time.time()-t,1),'peak_rss_MB',round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024,1))
