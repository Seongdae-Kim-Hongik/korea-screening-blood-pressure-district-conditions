#  읽기만: 04_분석/HBP/{config,panel,panel_INFO,HM_best}_HBP_std3.*, results_std3/nb_HBP.graph. 쓰기: 04_분석/HBP/results_std3_extra2/
#  사용(01_스크립트/): ST_GRAPH=... Rscript 88x_hbpx_extra2.R <GROUP>   GROUP = vp(D163) | bch(D145) | forced(D264) | log1p(B079b)
suppressPackageStartupMessages({library(INLA);library(sf);library(spdep);library(jsonlite)})
GROUP<-commandArgs(trailingOnly=TRUE)[1];stopifnot(!is.na(GROUP))
TAG<-"HBP";SUF<-"_std3"
ROOT<-normalizePath(file.path(dirname(sub("--file=","",grep("--file=",commandArgs(),value=TRUE))),".."))
SHP<-Sys.getenv("ST_SHP",file.path(normalizePath(file.path(dirname(sub("--file=","",grep("--file=",commandArgs(),value=TRUE))),"..")),"data","boundary","final.shp"))
OUTD<-file.path(ROOT,"04_분석",TAG);RESR<-file.path(OUTD,paste0("results",SUF));RES<-file.path(OUTD,"results_std3_extra2");dir.create(RES,showWarnings=FALSE)
inla.setOption(num.threads="1:1")
LOG<-function(...)cat(sprintf("[88x %s %s] ",GROUP,format(Sys.time(),"%H:%M:%S")),sprintf(...),"\n",sep="")
S<-fromJSON(file.path(OUTD,sprintf("config_%s%s.json",TAG,SUF)),simplifyVector=TRUE)
INFO<-fromJSON(file.path(OUTD,sprintf("panel_INFO_%s%s.json",TAG,SUF)))
DD<-read.csv(file.path(OUTD,sprintf("panel_%s%s.csv",TAG,SUF)),fileEncoding="UTF-8-BOM",stringsAsFactors=FALSE);DD$fbd_region<-enc2utf8(DD$fbd_region)
HB<-readLines(file.path(OUTD,sprintf("HM_best_%s%s.txt",TAG,SUF)));kv<-function(k)sub(paste0("^",k,"="),"",grep(paste0("^",k,"="),HB,value=TRUE)[1])
MAINFAM<-kv("main_family");BEST<-kv("best_set");FORCED<-S$forced;SETS<-lapply(S$sets_after_vif,as.character);HYPV<-SETS[[BEST]];MAINV<-unique(c(HYPV,FORCED))
stopifnot(length(HYPV)==10,length(FORCED)==5)
G<-st_read(SHP,quiet=TRUE);G$region<-enc2utf8(G$region);n<-nrow(G)
g<-inla.read.graph(file.path(RESR,sprintf("nb_%s.graph",TAG)));stopifnot(g$n==n)
if(nzchar(Sys.getenv("ST_GRAPH"))){sg<-inla.read.graph(Sys.getenv("ST_GRAPH"));stopifnot(all(sg$nnbs==g$nnbs))}
DD<-DD[order(DD$year,match(DD$fbd_region,G$region)),];DD$area<-match(DD$fbd_region,G$region);stopifnot(!anyNA(DD$area))
Y0<-min(DD$year);DD$time<-DD$year-Y0+1;DD$yiid<-DD$time;DD$id<-seq_len(nrow(DD))
pcU<-function(u=0.5,a=0.01,pu=0.5,pa=2/3)list(prec=list(prior="pc.prec",param=c(u,a)),phi=list(prior="pc",param=c(pu,pa)))
pc<-pcU();pcp<-list(prec=list(prior="pc.prec",param=c(0.5,0.01)))
CF<-list(mean=0,prec=4,mean.intercept=0,prec.intercept=0.001)
SP<-"f(area,model='bym2',graph=g,scale.model=TRUE,constr=TRUE,hyper=pc)"
TI<-"f(time,model='rw1',scale.model=TRUE,hyper=pcp)";IT<-"f(yiid,model='iid',hyper=pcp)"
bt<-function(v)sprintf("`%s`",v)
fit<-function(vars,data=DD,config=FALSE,cpo=FALSE){
  rhs<-c("1",if(length(vars))bt(vars),SP,TI,IT);form<-as.formula(paste("cases ~",paste(rhs,collapse="+")))
  inla(form,family=MAINFAM,data=data,E=E,control.fixed=CF,control.compute=list(dic=TRUE,waic=TRUE,cpo=cpo,config=config),
       control.inla=list(control.vb=list(emergency=50)),control.predictor=list(compute=TRUE),verbose=FALSE)}
irr<-function(m,v){r<-m$summary.fixed[v,,drop=FALSE];data.frame(cov=v,IRR=exp(r$mean),lo=exp(r$`0.025quant`),hi=exp(r$`0.975quant`),
  P_gt1=sapply(v,function(x)1-inla.pmarginal(0,m$marginals.fixed[[x]])),cred=(r$`0.025quant`>0|r$`0.975quant`<0),stringsAsFactors=FALSE)}
hp<-function(m,pat){h<-m$summary.hyperpar;k<-grep(pat,rownames(h));if(length(k))h[k[1],"mean"] else NA}
save_fit<-function(an,m,vars,data,t0,note){
  r<-irr(m,vars);r$role<-ifelse(r$cov%in%HYPV,"hypothesis","forced")
  out<-data.frame(analysis=an,r,WAIC=m$waic$waic,DIC=m$dic$dic,n_obs=sum(!is.na(data$cases)),n_regions=length(unique(data$area[!is.na(data$cases)])),
    phi=hp(m,"^Phi for area"),minutes=as.numeric(difftime(Sys.time(),t0,units="mins")),note=note,stringsAsFactors=FALSE,row.names=NULL)
  write.csv(out,file.path(RES,sprintf("%s.csv",an)),row.names=FALSE,fileEncoding="UTF-8");LOG("%s WAIC %.2f n_obs %d",an,out$WAIC[1],out$n_obs[1]);out}
area_eff<-function(m,lab){sr<-m$summary.random$area[1:n,]
  data.frame(model=lab,area=1:n,fbd_region=G$region,logRR_mean=sr$mean,logRR_sd=sr$sd,logRR_lo=sr$`0.025quant`,logRR_hi=sr$`0.975quant`,
    P_gt1=sapply(1:n,function(i)1-inla.pmarginal(0,m$marginals.random$area[[i]])),stringsAsFactors=FALSE)}
set.seed(20261126)

## D163 — 분산 비 사후 구간(88h 점추정 복제 + 사후표본 1000)
if(GROUP=="vp"){t0<-Sys.time()
  m<-fit(MAINV,config=TRUE,cpo=TRUE);LOG("main refit WAIC %.2f",m$waic$waic);save_fit("D163_main_refit_fixed",m,MAINV,DD,t0,"주모형 재적합(88h 와 같은 사양·config=TRUE)")
  X<-model.matrix(as.formula(paste("~",paste(bt(MAINV),collapse="+"))),DD);colnames(X)<-gsub("`","",colnames(X));Xc<-X[,-1,drop=FALSE]
  HYC<-colnames(Xc)[colnames(Xc)%in%HYPV]
  comp_fun<-function(b,ra,phi,tau,tim,yi,eta){fx<-as.vector(Xc%*%b[colnames(Xc)]);fxh<-as.vector(Xc[,HYC,drop=FALSE]%*%b[HYC]);fxf<-fx-fxh
    comb<-ra[1:n][DD$area];ustar<-ra[(n+1):(2*n)][DD$area];str<-sqrt(phi/tau)*ustar;unstr<-comb-str;tt<-tim[DD$time]+yi[DD$yiid]
    v<-c(fixed_covariates=var(fx),fixed_hypothesis=var(fxh),fixed_forced_controls=var(fxf),spatial_structured=var(str),spatial_unstructured=var(unstr),year_effects=var(tt))
    list(v=v,tot=var(eta),vsum=sum(v[c("fixed_covariates","spatial_structured","spatial_unstructured","year_effects")]))}
  # (a) 88h 점추정(사후평균 대입) 복제
  b<-m$summary.fixed$mean;names(b)<-gsub("`","",rownames(m$summary.fixed))
  P0<-comp_fun(b,m$summary.random$area$mean,hp(m,"^Phi for area"),hp(m,"^Precision for area"),m$summary.random$time$mean,m$summary.random$yiid$mean,m$summary.linear.predictor$mean)
  # (b) 사후표본
  NS<-1000L;SM<-inla.posterior.sample(NS,m,num.threads="1:1",seed=20261126L);ln<-rownames(SM[[1]]$latent);ln2<-gsub("`","",ln);hn<-names(SM[[1]]$hyperpar)
  ip<-grep("^Predictor:",ln);ia<-grep("^area:",ln);itm<-grep("^time:",ln);iy<-grep("^yiid:",ln);stopifnot(length(ia)==2*n,length(ip)==nrow(DD))
  ib<-match(paste0(colnames(Xc),":1"),ln2);stopifnot(!anyNA(ib))
  iphi<-grep("^Phi for area",hn);itau<-grep("^Precision for area",hn)
  RS<-t(sapply(SM,function(s){L<-s$latent[,1];bb<-setNames(L[ib],colnames(Xc));o<-comp_fun(bb,L[ia],s$hyperpar[iphi],s$hyperpar[itau],L[itm],L[iy],L[ip]);c(o$v/o$tot,tot=o$tot)}))
  write.csv(RS,file.path(RES,"D163_varshare_draws.csv"),row.names=FALSE)
  nm<-names(P0$v)
  out<-data.frame(component=c(nm,"linear_predictor_total"),
    variance_plugin=c(P0$v,P0$tot),share_plugin=c(P0$v/P0$tot,1),share_of_sum_plugin=c(P0$v/P0$vsum,NA),
    draw_mean=c(colMeans(RS[,nm]),mean(RS[,"tot"])),draw_median=c(apply(RS[,nm],2,median),median(RS[,"tot"])),
    draw_lo95=c(apply(RS[,nm],2,quantile,0.025),quantile(RS[,"tot"],0.025)),draw_hi95=c(apply(RS[,nm],2,quantile,0.975),quantile(RS[,"tot"],0.975)),n_draws=NS)
  write.csv(out,file.path(RES,"D163_variance_partition_CrI.csv"),row.names=FALSE);print(out);LOG("done %.1f min",as.numeric(difftime(Sys.time(),t0,units="mins")))}

## D145 — 2019-24 행정 변경 시군구 제외(군위 2023 경북→대구, 부천 2024 일반구 부활): cases NA, 그래프 유지
if(GROUP=="bch"){t0<-Sys.time();EXR<-c("대구시군위군","경기도부천시");stopifnot(all(EXR%in%DD$fbd_region))
  d<-DD;d$cases[d$fbd_region%in%EXR]<-NA;m<-fit(MAINV,data=d)
  save_fit("D145_excl_boundary_2019_24",m,MAINV,d,t0,"군위군(2023-07 경북→대구)·부천시(2024-01 일반구 부활) 6년 cases 결측 처리, 그래프·공변량 z 유지")}

## D264 — 강제통제 5개만 vs 주모형(10+5): 지역효과(BYM2 총효과, log RR) 같은 척도 비교
if(GROUP=="forced"){t0<-Sys.time()
  m1<-fit(MAINV);save_fit("D264_main_refit",m1,MAINV,DD,t0,"주모형 재적합");t0<-Sys.time()
  m0<-fit(FORCED);save_fit("D264_forced_only",m0,FORCED,DD,t0,"강제통제 5개만")
  A<-rbind(area_eff(m1,"main_10plus5"),area_eff(m0,"forced_only_5"));write.csv(A,file.path(RES,"D264_area_effects.csv"),row.names=FALSE,fileEncoding="UTF-8")
  a1<-A$logRR_mean[A$model=="main_10plus5"];a0<-A$logRR_mean[A$model=="forced_only_5"]
  cls<-function(p)ifelse(p>0.95,"hot",ifelse(p<0.05,"cold","neutral"));c1<-cls(A$P_gt1[A$model=="main_10plus5"]);c0<-cls(A$P_gt1[A$model=="forced_only_5"])
  # 지역 평균 잔차 log RR(관측/적합 아님: 지역효과 + 연도효과 제외한 고정효과 제외 = 지역효과만) 외에 log(관측/고정효과만 적합) 도 함께
  res_fix<-function(m,vars){b<-m$summary.fixed$mean;names(b)<-gsub("`","",rownames(m$summary.fixed));X<-as.matrix(DD[,vars,drop=FALSE]);lp<-b["(Intercept)"]+X%*%b[vars]
    tapply(DD$cases,DD$area,sum)/tapply(DD$E*exp(as.vector(lp)),DD$area,sum)}
  r1<-log(res_fix(m1,MAINV));r0<-log(res_fix(m0,FORCED))
  out<-data.frame(quantity=c("BYM2_total_area_effect_logRR","area_residual_logSIR_after_fixed"),
    spearman=c(cor(a1,a0,method="spearman"),cor(r1,r0,method="spearman")),pearson=c(cor(a1,a0),cor(r1,r0)),
    sd_forced_only=c(sd(a0),sd(r0)),sd_main=c(sd(a1),sd(r1)),sd_ratio_main_over_forced=c(sd(a1)/sd(a0),sd(r1)/sd(r0)),
    n_hot_forced=c(sum(c0=="hot"),NA),n_cold_forced=c(sum(c0=="cold"),NA),n_hot_main=c(sum(c1=="hot"),NA),n_cold_main=c(sum(c1=="cold"),NA),
    class_agree=c(mean(c0==c1),NA),WAIC_forced=m0$waic$waic,WAIC_main=m1$waic$waic,
    prec_area_forced=hp(m0,"^Precision for area"),prec_area_main=hp(m1,"^Precision for area"),phi_forced=hp(m0,"^Phi for area"),phi_main=hp(m1,"^Phi for area"))
  write.csv(out,file.path(RES,"D264_forced_vs_main_compare.csv"),row.names=FALSE);print(out);print(table(forced=c0,main=c1))}

## B079b — 585j 정의: 주모형 연속 공변량 전부 raw → x<0 NA → log1p → NA 평균 대치 → z(scale)
if(GROUP=="log1p"){t0<-Sys.time();d<-DD
  for(v in MAINV){x<-d[[paste0(v,"_raw")]];stopifnot(!is.null(x));x[x<0]<-NA;z<-log1p(x);z[is.na(z)]<-mean(z,na.rm=TRUE);d[[v]]<-as.numeric(scale(z))}
  m<-fit(MAINV,data=d);save_fit("B079b_all_log1p_z",m,MAINV,d,t0,"585j 규칙: 주모형 15변수 모두 log(x+1) 뒤 z(1 SD), RR 은 log1p 척도 1 SD 당")}
LOG("end")
