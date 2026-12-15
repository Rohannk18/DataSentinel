const assert=require('node:assert/strict')
const ui={}
const document={getElementById(id){return ui[id]??={value:'',selectedIndex:0,checked:['space','nfc'].includes(id),showModal(){},close(){}}}}
const setInterval=()=>{}
const code=require('fs').readFileSync(__dirname+'/index.html','utf8').split('<script>')[1].split('</script>')[0]
eval(code+String.raw`
assert.equal(proposals().length,4)
$('digits').checked=true
$('script').value='Kannada'
assert.deepEqual(proposals().map(x=>x[3]),['ಕಿರಣ್','45'])
$('script').value='Devanagari'
assert.deepEqual(proposals().map(x=>x[3]),['प्रिया शर्मा','21','15','15'])
locks.add(3)
assert.equal(proposals().length,1)
locks.clear()
resetScope()
$('range').value='2-3'
cols.add(3)
assert.deepEqual(proposals().map(x=>x[3]),['21','45'])
preview()
$('p0').checked=true
$('apply').onclick()
assert.equal(data.rows[1][3],'21')
assert.equal(data.rows[2][3],'೪೫')
move(false)
assert.equal(data.rows[1][3],'२१')
move(true)
assert.equal(data.rows[1][3],'21')
resetScope()
selected.add('2,3')
assert.equal(proposals().length,1)
locks.add(3)
assert.equal(proposals().length,0)
assert.equal(script('ರವಿ Kumar'),'Mixed')
console.log('Repair checks passed')
`)
