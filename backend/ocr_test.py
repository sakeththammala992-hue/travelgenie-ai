import urllib.request, json, uuid
boundary='----tg'+uuid.uuid4().hex
data=open('test_receipt.png','rb').read()
head=(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="receipt.png"\r\nContent-Type: image/png\r\n\r\n').encode()
body=head+data+(f'\r\n--{boundary}--\r\n').encode()
r=urllib.request.Request('http://127.0.0.1:8027/api/receipts/scan',data=body,headers={'Content-Type':f'multipart/form-data; boundary={boundary}'})
out=json.loads(urllib.request.urlopen(r,timeout=180).read())
print('METHOD', out.get('method'))
print('TEXT', out.get('extracted_text'))
print('PARSED', out.get('parsed'))
