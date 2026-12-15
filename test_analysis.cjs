const assert=require('node:assert/strict')
const ui={},document={getElementById(id){return ui[id]??={value:'',selectedIndex:0,checked:false}}}
const setInterval=()=>{}
const code=require('fs').readFileSync(__dirname+'/index.html','utf8').split('<script>')[1].split('</script>')[0]
eval(code+String.raw`
assert.equal(classify('trim extra spaces'),'trim')
assert.equal(classify('find duplicates'),'fuzzy')
assert.equal(classify('translate to Hindi'),'Hindi')
assert.equal(classify('no idea'),null)
assert.equal(transcribe('भारत','Kannada'),'ಭಾರತ')
assert.equal(transcribe('ಭಾರತ','Hindi'),'भारत')
assert.equal(similarity('kiran','kiron'),.8)
assert(outlier('999',statsOf(['1','2','3','4','999'])))
assert.equal(statsOf(['1','abc','']).mean,'')
assert.equal(statsOf(['१','೩','']).mean,'2')
assert.equal(statsOf(['a','b','b','']).mode,'b')
steps=['median'];assert.deepEqual(flowEdits(),[[3,3,'','15']])
locks.add(3);assert.deepEqual(flowEdits(),[])
locks.clear();$('range').value='1-4';assert.equal(flowEdits()[0][3],'21')
steps=['forward'];assert.equal(flowEdits()[0][3],'೪೫')
steps=['Hindi'];assert.equal(flowEdits().find(c=>c[0]===2)[3],'बेंगलुरु')
console.log('Analysis checks passed')
`)
