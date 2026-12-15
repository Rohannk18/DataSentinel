const assert=require('node:assert/strict')
const ui={},document={querySelector(){return {}},getElementById(id){return ui[id]??={value:'',selectedIndex:0,checked:['space','nfc'].includes(id),showModal(){},close(){}}}}
const setInterval=()=>{},confirm=()=>true,alert=e=>{throw Error(e)}
const location={protocol:'file:'},localStorage={getItem(k){return this[k]},setItem(k,v){this[k]=v}}
const html=require('fs').readFileSync(__dirname+'/index.html','utf8')
eval('(async()=>{'+html.split('<script>')[1].split('</script>')[0]+String.raw`
assert.deepEqual(parseLocal('a.csv','a,b\r\n"one,two","x""y"\r\n').rows,[['one,two','x"y']])
assert.throws(()=>parseLocal('a.csv','a,b\n1'))
$('digits').checked=true;$('script').value='Kannada';preview()
$('p0').checked=true;$('p1').checked=true;$('apply').onclick()
assert.equal(data.rows[2][3],'45')
await checkpoint()
let id=(await api('/versions')).items[0][0]
data.rows[2][3]='test'
await openVersion(id)
assert.equal(data.rows[2][3],'45')
move(false)
assert.equal(data.rows[2][3],'೪೫')
console.log('Offline import, restore and undo passed')
})()`)
