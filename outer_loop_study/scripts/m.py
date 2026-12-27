A={"lk":4.,"leth":400.,"lmax":800.}
M={"Scaled layer (=DOB-PI 240, 250)":(3,{},250.),"Best DOB-PI":(5,{"phi":.5,"ks":100.},300.),"DOB-PI, second-order NDO":(5,{"phi":.5,"ks":60.,"obs2":1,"obs_z":.7},250.),
"Varying gain, fixed observer":(3,{"phi0":1.75},150.),"Scaled layer + adaptive observer":(3,dict(A),40.),"New, lam0=40":(3,{"phi0":1.5,**A},40.),"New, lam0=60":(3,{"phi0":1.5,**A},60.),"New, lam0=100":(3,{"phi0":1.5,**A},100.),"New, no saturation, 60":(3,{"phi0":1.5,"nosat":1,**A},60.)}
