import java.io.*;
import java.math.BigInteger;
import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.util.*;
import java.util.stream.*;
import org.bouncycastle.asn1.*;
import org.bouncycastle.asn1.nist.NISTObjectIdentifiers;
import org.bouncycastle.asn1.x509.*;
import org.bouncycastle.asn1.x500.X500Name;
import org.bouncycastle.cert.*;
import org.bouncycastle.cert.jcajce.*;
import org.bouncycastle.cms.*;
import org.bouncycastle.cms.jcajce.*;
import org.bouncycastle.operator.*;
import org.bouncycastle.operator.jcajce.*;
import org.bouncycastle.jce.provider.BouncyCastleProvider;
import org.bouncycastle.tsp.*;
import org.bouncycastle.tsp.ers.*;
import org.bouncycastle.util.CollectionStore;

// Test-only local RFC3161 TSA and real BC RFC4998 hash renewal. No network/production trust.
public class ERSBench {
 static final String BC="BC";
 static final AlgorithmIdentifier SHA256=new AlgorithmIdentifier(NISTObjectIdentifiers.id_sha256);
 static final AlgorithmIdentifier SHA512=new AlgorithmIdentifier(NISTObjectIdentifiers.id_sha512);
 static DigestCalculatorProvider provider;
 static TimeStampResponseGenerator tsa;
 static SignerInformationVerifier verifier;
 static TimeStampRequestGenerator request;
 static long serial=1;
 static X509CertificateHolder certificate;
 static void setup() throws Exception {
   Security.addProvider(new BouncyCastleProvider());
   provider=new JcaDigestCalculatorProviderBuilder().setProvider(BC).build();
   KeyPairGenerator kpg=KeyPairGenerator.getInstance("RSA",BC); kpg.initialize(2048); KeyPair kp=kpg.generateKeyPair();
   Date now=new Date(); X500Name name=new X500Name("CN=Palimpsest LOCAL TEST TSA");
   JcaX509v3CertificateBuilder b=new JcaX509v3CertificateBuilder(name,BigInteger.ONE,new Date(now.getTime()-86400000),new Date(now.getTime()+86400000),name,kp.getPublic());
   b.addExtension(Extension.basicConstraints,true,new BasicConstraints(false));
   b.addExtension(Extension.keyUsage,true,new KeyUsage(KeyUsage.digitalSignature));
   b.addExtension(Extension.extendedKeyUsage,true,new ExtendedKeyUsage(KeyPurposeId.id_kp_timeStamping));
   ContentSigner cs=new JcaContentSignerBuilder("SHA256withRSA").setProvider(BC).build(kp.getPrivate());
   certificate=b.build(cs);
   SignerInfoGenerator sig=new JcaSignerInfoGeneratorBuilder(provider).build(new JcaContentSignerBuilder("SHA256withRSA").setProvider(BC).build(kp.getPrivate()),certificate);
   TimeStampTokenGenerator tokgen=new TimeStampTokenGenerator(sig,provider.get(SHA256),new ASN1ObjectIdentifier("1.2.3.4.1"));
   tokgen.addCertificates(new CollectionStore<X509CertificateHolder>(List.of(certificate)));
   tsa=new TimeStampResponseGenerator(tokgen,TSPAlgorithms.ALLOWED);
   verifier=new JcaSimpleSignerInfoVerifierBuilder().setProvider(BC).build(certificate);
   request=new TimeStampRequestGenerator();request.setCertReq(true);
 }
 static TimeStampResponse issue(TimeStampRequest r)throws Exception{
   TimeStampResponse resp=tsa.generateGrantedResponse(r,BigInteger.valueOf(++serial),new Date());
   resp.validate(r);return resp;
 }
 static ERSData datum(List<Path> paths)throws Exception{
   List<ERSData> data=new ArrayList<>();for(Path p:paths)data.add(new ERSFileData(p.toFile()));
   return data.size()==1?data.get(0):new ERSDataGroup(data);
 }
 static ERSEvidenceRecord newRecord(List<Path> paths)throws Exception{
   ERSArchiveTimeStampGenerator g=new ERSArchiveTimeStampGenerator(provider.get(SHA256));
   g.addData(datum(paths));TimeStampRequest r=g.generateTimeStampRequest(request,BigInteger.valueOf(++serial));
   return new ERSEvidenceRecordGenerator(provider).generate(g.generateArchiveTimeStamp(issue(r)));
 }
 static byte[] der(ERSEvidenceRecord e)throws Exception{return e.toASN1Structure().getEncoded(ASN1Encoding.DER);}
 static ERSEvidenceRecord parse(byte[] b)throws Exception{return new ERSEvidenceRecord(b,provider);}
 static void standardVerify(ERSEvidenceRecord e,List<Path> p,boolean isRenewed) throws Exception{
   e.validatePresent(datum(p),new Date());e.validate(verifier);
   var chains=e.toASN1Structure().getArchiveTimeStampSequence().getArchiveTimeStampChains();
   if(chains.length!=(isRenewed?2:1))throw new IllegalStateException("chain count");
   for(var chain:chains)
     for(var stamp:chain.getArchiveTimestamps())
       new TimeStampToken(stamp.getTimeStamp()).validate(verifier);
   if(!chains[0].getArchiveTimestamps()[0].getDigestAlgorithmIdentifier().getAlgorithm().equals(SHA256.getAlgorithm()))throw new IllegalStateException("old digest");
   if(isRenewed&&!chains[1].getArchiveTimestamps()[0].getDigestAlgorithmIdentifier().getAlgorithm().equals(SHA512.getAlgorithm()))throw new IllegalStateException("new digest");
 }
 static byte[] hash(String algo,byte[]...data)throws Exception{
   MessageDigest md=MessageDigest.getInstance(algo,BC);for(byte[] d:data)md.update(d);return md.digest();
 }
 static byte[] fileHash(String algo,Path p)throws Exception{
   MessageDigest md=MessageDigest.getInstance(algo,BC);try(InputStream f=Files.newInputStream(p)){byte[] b=new byte[65536];int n;while((n=f.read(b))!=-1)md.update(b,0,n);}return md.digest();
 }
 static byte[] frame(byte[]...data)throws Exception{
   ByteArrayOutputStream out=new ByteArrayOutputStream();DataOutputStream d=new DataOutputStream(out);
   for(byte[] x:data){d.writeLong(x.length);d.write(x);}return out.toByteArray();
 }
 static byte[] tree(String algo,List<byte[]> leaves)throws Exception{
   List<byte[]> x=new ArrayList<>(leaves);
   while(x.size()>1){List<byte[]> y=new ArrayList<>();for(int i=0;i<x.size();i+=2)y.add(hash(algo,new byte[]{1},x.get(i),x.get(Math.min(i+1,x.size()-1))));x=y;}return x.get(0);
 }
 static byte[] groupRoot(List<Path> paths,String algo,byte[] prior)throws Exception{
   List<byte[]> ls=new ArrayList<>();for(Path p:paths)ls.add(hash(algo,new byte[]{0},frame(p.getFileName().toString().getBytes(StandardCharsets.UTF_8),fileHash(algo,p),prior)));
   return tree(algo,ls);
 }
 record Custom(byte[] root,byte[] token){}
 static Custom customOld(List<Path> p)throws Exception{
   byte[] h=groupRoot(p,"SHA-256",new byte[0]);return new Custom(h,issue(request.generate(SHA256,h,BigInteger.valueOf(++serial))).getTimeStampToken().getEncoded());
 }
 static void verifyToken(byte[] root,byte[] token)throws Exception{
   TimeStampToken t=new TimeStampToken(new CMSSignedData(token));
   if(!Arrays.equals(root,t.getTimeStampInfo().getMessageImprintDigest()))throw new IllegalStateException("imprint");
   t.validate(verifier);
 }
 static Custom customNew(Custom old,List<Path> p)throws Exception{
   if(!Arrays.equals(old.root,groupRoot(p,"SHA-256",new byte[0])))throw new IllegalStateException("old data changed");
   verifyToken(old.root,old.token);
   byte[] h=groupRoot(p,"SHA-512",frame(old.root,old.token));return new Custom(h,issue(request.generate(SHA512,h,BigInteger.valueOf(++serial))).getTimeStampToken().getEncoded());
 }
 static void customVerify(Custom old,Custom cur,List<Path> p)throws Exception{
   if(!Arrays.equals(old.root,groupRoot(p,"SHA-256",new byte[0])))throw new IllegalStateException("old data");
   verifyToken(old.root,old.token);
   if(!Arrays.equals(cur.root,groupRoot(p,"SHA-512",frame(old.root,old.token))))throw new IllegalStateException("new data");
   verifyToken(cur.root,cur.token);
 }
 static byte[] customBytes(Custom old,Custom cur)throws Exception{return frame(old.root,old.token,cur.root,cur.token);}
 static Custom[] parseCustom(byte[] b)throws Exception{
   DataInputStream in=new DataInputStream(new ByteArrayInputStream(b));byte[][] x=new byte[4][];
   for(int i=0;i<4;i++){long n=in.readLong();if(n<0||n>10000000)throw new IOException("bad length");x[i]=in.readNBytes((int)n);if(x[i].length!=n)throw new EOFException();}
   if(in.read()!=-1)throw new IOException("trailing bytes");return new Custom[]{new Custom(x[0],x[1]),new Custom(x[2],x[3])};
 }
 static double ms(long start){return (System.nanoTime()-start)/1e6;}
 static long size(List<Path> p){long n=0;for(Path x:p)try{n+=Files.size(x);}catch(IOException e){throw new RuntimeException(e);}return n;}
 static void trial(String mode,List<List<Path>> groups,String corpus,int k,String order,int rep,PrintWriter out)throws Exception{
   List<Object> olds=new ArrayList<>();for(var p:groups){
     if(mode.equals("bc")){ERSEvidenceRecord e=newRecord(p);standardVerify(e,p,false);olds.add(der(e));}
     else{Custom e=customOld(p);verifyToken(e.root,e.token);olds.add(e);}
   }
   List<Integer> idx=IntStream.range(0,groups.size()).boxed().collect(Collectors.toList());
   if(order.equals("shortest"))idx.sort(Comparator.comparingLong(i->size(groups.get(i))));
   long start=System.nanoTime();List<Object> renewed=new ArrayList<>();List<Integer> renewedIndices=new ArrayList<>();
   for(int i:idx){var p=groups.get(i);long t=System.nanoTime();int bytes;
      if(mode.equals("bc")){
        ERSEvidenceRecord e=parse((byte[])olds.get(i));ERSData data=datum(p);
        TimeStampRequest req=e.generateHashRenewalRequest(provider.get(SHA512),data,request,BigInteger.valueOf(++serial));
        ERSEvidenceRecord n=e.renewHash(provider.get(SHA512),data,issue(req));
        byte[] encoded=der(n);bytes=encoded.length;
        // closure includes DER roundtrip, complete group membership plus token checks
        standardVerify(parse(encoded),p,true);renewed.add(encoded);
      }else{
        Custom old=(Custom)olds.get(i);Custom n=customNew(old,p);byte[] encoded=customBytes(old,n);Custom[] pair=parseCustom(encoded);customVerify(pair[0],pair[1],p);
        bytes=encoded.length;renewed.add(encoded);
      }
      renewedIndices.add(i);
      out.printf(Locale.ROOT,"%s,%s,%d,%s,%d,%d,%d,%d,%.6f,%.6f,%d%n",corpus,mode,k,order,rep,i,p.size(),size(p),ms(t),ms(start),bytes);
   }
   out.flush();
   for(int j=0;j<renewed.size();j++){
      int i=renewedIndices.get(j);var p=groups.get(i);
      if(mode.equals("bc"))standardVerify(parse((byte[])renewed.get(j)),p,true);
      else {Custom[] pair=parseCustom((byte[])renewed.get(j));customVerify(pair[0],pair[1],p);}
   }
   System.err.printf("verified all %s %s k=%d %s rep=%d groups=%d objects=%d%n",corpus,mode,k,order,rep,groups.size(),groups.stream().mapToInt(List::size).sum());
 }
 static void negativeTests(List<Path> p)throws Exception{
   ERSEvidenceRecord old=newRecord(p);standardVerify(old,p,false);
   ERSData d=datum(p);TimeStampRequest req=old.generateHashRenewalRequest(provider.get(SHA512),d,request);
   var fresh=old.renewHash(provider.get(SHA512),d,issue(req));standardVerify(parse(der(fresh)),p,true);
   // Change a copy, never modify corpus.
   Path bad=Files.createTempFile("pal-bad",".bin");Files.write(bad,new byte[]{17,23,41});
   List<Path> mutated=new ArrayList<>(p);mutated.set(0,bad);
   boolean badRejected=false;try{standardVerify(parse(der(fresh)),mutated,true);}catch(Exception e){badRejected=true;}
   boolean wrongRejected=false;try{old.renewHash(provider.get(SHA512),d,issue(request.generate(SHA512,new byte[64])));}catch(Exception e){wrongRejected=true;}
   Custom co=customOld(p),cn=customNew(co,p);customVerify(co,cn,p);
   boolean customReject=false;try{customVerify(co,cn,mutated);}catch(Exception e){customReject=true;}
   Files.delete(bad);
   if(!customReject||!badRejected||!wrongRejected)throw new IllegalStateException("negative checks failed");
   System.err.println("NEGATIVE valid DER, changed data rejected, wrong imprint rejected, SHA256->SHA512, two chains");
 }
 public static void main(String[] args)throws Exception{
   setup();
   Path dir=Path.of(args[0]);String corpus=dir.getFileName().toString();List<Path> p;
   try(var s=Files.list(dir)){p=s.filter(x->x.toString().endsWith(".bin")).sorted().collect(Collectors.toList());}
   if(args.length>=4&&Integer.parseInt(args[3])>0)p=p.subList(0,Math.min(p.size(),Integer.parseInt(args[3])));
   negativeTests(p.subList(0,Math.min(3,p.size())));
   if(args[1].equals("test"))return;
   final int count=p.size();int[] sizes=args.length>=5?Arrays.stream(args[4].split(",")).mapToInt(x->x.equals("all")?count:Integer.parseInt(x)).toArray():new int[]{1,8,64,count};int reps=Integer.parseInt(args[2]);
   try(PrintWriter out=new PrintWriter(Files.newBufferedWriter(Path.of(args[1])))){
     out.println("corpus,implementation,batch_size,order,rep,group_id,objects,bytes,closure_ms,elapsed_ms,evidence_bytes");
     List<String[]> cases=new ArrayList<>();
     for(int k:sizes)for(String mode:List.of("bc","custom"))for(String order:List.of("FIFO","shortest"))for(int r=0;r<reps;r++)cases.add(new String[]{mode,""+k,order,""+r});
     Collections.shuffle(cases,new Random(20261231));
     for(String[] c:cases){
        int k=Integer.parseInt(c[1]);List<List<Path>> groups=new ArrayList<>();
        for(int i=0;i<p.size();i+=k)groups.add(new ArrayList<>(p.subList(i,Math.min(i+k,p.size()))));
        trial(c[0],groups,corpus,k,c[2],Integer.parseInt(c[3]),out);
     }
   }
 }
}
