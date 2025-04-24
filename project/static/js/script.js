document.getElementById('getLocationBtn').addEventListener('click', function() {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(showPosition, showError);
    } else {
      document.getElementById('location').innerHTML = "Geolocation غير مدعوم في متصفحك";
    }
  });
  
  function showPosition(position) {
    var lat = position.coords.latitude;
    var lon = position.coords.longitude;
    document.getElementById('location').innerHTML = "إحداثيات الموقع: " + lat + ", " + lon;
    // يمكنك إرسال الإحداثيات إلى الـ API هنا
    sendLocationToAPI(lat, lon);
  }
  
  function showError(error) {
    switch(error.code) {
      case error.PERMISSION_DENIED:
        document.getElementById('location').innerHTML = "لم يتم منح إذن الوصول للموقع.";
        break;
      case error.POSITION_UNAVAILABLE:
        document.getElementById('location').innerHTML = "تعذر الحصول على الموقع.";
        break;
      case error.TIMEOUT:
        document.getElementById('location').innerHTML = "طلب الموقع استغرق وقتًا طويلًا.";
        break;
      case error.UNKNOWN_ERROR:
        document.getElementById('location').innerHTML = "حدث خطأ غير معروف.";
        break;
    }
  }
  
  function sendLocationToAPI(lat, lon) {
    // يمكنك استخدام `fetch` أو أي مكتبة مثل Axios لإرسال الإحداثيات إلى API
    fetch('/api/location/', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        latitude: lat,
        longitude: lon
      })
    })
    .then(response => response.json())
    .then(data => {
      console.log('تم إرسال الموقع بنجاح:', data);
    })
    .catch((error) => {
      console.error('حدث خطأ:', error);
    });
  }
  
  