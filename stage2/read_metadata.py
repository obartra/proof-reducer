import json,sys
from stage2.run import G,execute,batches,environment
project=sys.argv[1];t,c,e=environment('4.35.0'if project=='grh'else'4.34.1');p=G/project;out=p/'metadata';out.mkdir(exist_ok=True)
for i,batch in enumerate(batches(json.loads((p/'metadata-request.json').read_text()))):
 request=out/(str(i)+'-request.json');request.write_text(json.dumps(dict(modules=batch,raw=False,selected_only=True,metadata_only=True))+'\n')
 execute([str(c/'reader'),str(request)],e,project+'-metadata-'+str(i),out/(str(i)+'.jsonl'))
print(project,'metadata complete',flush=True)
