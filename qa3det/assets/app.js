(function(){
  var q=document.getElementById('q'), grid=document.getElementById('grid'), none=document.getElementById('none');
  var chips=[].slice.call(document.querySelectorAll('.chip'));
  var cat='الكل', term='';
  function apply(){
    if(!grid) return;
    var cards=[].slice.call(grid.querySelectorAll('.card')), shown=0;
    cards.forEach(function(c){
      var okCat = cat==='الكل' ? true : (cat==='بيج سايز' ? c.dataset.size==='بيج سايز' : c.dataset.cat===cat);
      var okTerm = !term || c.dataset.name.indexOf(term)>-1;
      var show = okCat && okTerm;
      c.style.display = show ? '' : 'none';
      if(show) shown++;
    });
    if(none) none.style.display = shown ? 'none' : '';
  }
  if(q) q.addEventListener('input', function(){ term=(q.value||'').trim(); apply(); });
  chips.forEach(function(ch){ ch.addEventListener('click', function(){
    chips.forEach(function(x){x.classList.remove('on')}); ch.classList.add('on');
    cat=ch.dataset.c; apply();
  });});

  var form=document.querySelector('form.order');
  if(form){
    var price=parseFloat(form.dataset.price)||0;
    var gov=form.querySelector('select[name=gov]'), tot=document.getElementById('tot');
    var bd=document.getElementById('bdown');
    function fmt(n){ return n.toLocaleString('en-US',{maximumFractionDigits:2}); }
    function upd(){
      if(!tot) return;
      if(!gov || !gov.value){
        tot.textContent=fmt(price)+' ج.م + الشحن';
        if(bd) bd.textContent='سعر المنتج '+fmt(price)+' ج.م + الشحن حسب المحافظة (بيتضاف بعد اختيار المحافظة).';
        return;
      }
      var fee=parseFloat(gov.selectedOptions[0].dataset.fee)||0;
      tot.textContent=fmt(price+fee)+' ج.م';
      if(bd) bd.textContent='سعر المنتج '+fmt(price)+' ج.م + شحن '+gov.value+' '+fmt(fee)+' ج.م = '+fmt(price+fee)+' ج.م';
    }
    if(gov){ gov.addEventListener('change', upd); }
    upd();
    form.addEventListener('submit', function(e){
      e.preventDefault();
      var btn=form.querySelector('.submit');
      if(!window.ORDER_ENDPOINT){ btn.textContent='الطلب مش متوصل لسه'; btn.disabled=true; return; }
      var fd=new FormData(form);
      var body={code:form.dataset.code, title:form.dataset.name, price:price,
        name:fd.get('name'), phone:fd.get('phone'), gov:fd.get('gov'), size:fd.get('size'),
        addr:fd.get('addr'), notes:fd.get('notes'), fee:(gov.selectedOptions[0]||{}).dataset ? parseInt(gov.selectedOptions[0].dataset.fee,10)||0 : 0};
      btn.textContent='بنبعت…'; btn.disabled=true;
      fetch(window.ORDER_ENDPOINT,{method:'POST',mode:'no-cors',headers:{'Content-Type':'text/plain;charset=utf-8'},body:JSON.stringify(body)})
        .then(function(){ btn.textContent='تم استلام طلبك ✓'; })
        .catch(function(){ btn.textContent='حصلت مشكلة، جرب تاني'; btn.disabled=false; });
    });
  }
})();
