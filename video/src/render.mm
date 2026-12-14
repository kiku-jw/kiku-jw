#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <MetalPerformanceShaders/MetalPerformanceShaders.h>
static id<MTLDevice> dev;
static id<MTLCommandQueue> queue;
static id<MTLComputePipelineState> p, q;
static id<MTLTexture> tex, art, outA, outB, outC, outD;
static MPSImageGaussianBlur *blur, *broad;
static int w, h;
id<MTLTexture> make(int width, int height, MTLPixelFormat f, int n = 1) {
  auto d = [MTLTextureDescriptor texture2DDescriptorWithPixelFormat:f
                                                              width:width
                                                             height:height
                                                          mipmapped:NO];
  if (n > 1) {
    d.textureType = MTLTextureType2DArray;
    d.arrayLength = n;
  }
  d.storageMode = MTLStorageModeShared;
  d.usage = MTLTextureUsageShaderRead | MTLTextureUsageShaderWrite;
  return [dev newTextureWithDescriptor:d];
}
extern "C" int init(int W, int H, int num) {
  @autoreleasepool {
    w = W;
    h = H;
    dev = MTLCreateSystemDefaultDevice();
    queue = [dev newCommandQueue];
    if (!dev)
      return -2;
    NSError *err = nil;
    NSString *s = [NSString stringWithContentsOfFile:@"src/shader.metal"
                                            encoding:NSUTF8StringEncoding
                                               error:&err];
    id<MTLLibrary> lib = [dev newLibraryWithSource:s options:nil error:&err];
    if (!lib) {
      NSLog(@"%@", err);
      return -1;
    }
    p = [dev newComputePipelineStateWithFunction:
                 [lib newFunctionWithName:@"mainScene"]
                                           error:&err];
    q = [dev newComputePipelineStateWithFunction:
                 [lib newFunctionWithName:@"finishScene"]
                                           error:&err];
    if (!p || !q) {
      NSLog(@"%@", err);
      return -3;
    }
    tex = make(1024, 1024, MTLPixelFormatRGBA8Unorm, num);
    art = make(w, h, MTLPixelFormatRGBA8Unorm);
    outA = make(w, h, MTLPixelFormatRGBA16Float);
    outB = make(w, h, MTLPixelFormatRGBA16Float);
    outC = make(w, h, MTLPixelFormatRGBA16Float);
    outD = make(w, h, MTLPixelFormatRGBA8Unorm);
    blur = [[MPSImageGaussianBlur alloc] initWithDevice:dev sigma:w * 0.0045];
    blur.edgeMode = MPSImageEdgeModeClamp;
    broad = [[MPSImageGaussianBlur alloc] initWithDevice:dev sigma:w * 0.021];
    broad.edgeMode = MPSImageEdgeModeClamp;
    return 0;
  }
}
extern "C" void loadTexture(int i, void *pixels) {
  [tex replaceRegion:MTLRegionMake2D(0, 0, 1024, 1024)
         mipmapLevel:0
               slice:i
           withBytes:pixels
         bytesPerRow:4096
       bytesPerImage:4194304];
}
extern "C" void draw(float *param, int size, void *overlay, void *dest) {
  @autoreleasepool {
    [art replaceRegion:MTLRegionMake2D(0, 0, w, h)
           mipmapLevel:0
             withBytes:overlay
           bytesPerRow:w * 4];
    id<MTLCommandBuffer> cb = [queue commandBuffer];
    auto enc = [cb computeCommandEncoder];
    [enc setComputePipelineState:p];
    [enc setBytes:param length:size atIndex:0];
    [enc setTexture:tex atIndex:0];
    [enc setTexture:outA atIndex:1];
    [enc dispatchThreads:MTLSizeMake(w, h, 1)
        threadsPerThreadgroup:MTLSizeMake(16, 8, 1)];
    [enc endEncoding];
    [blur encodeToCommandBuffer:cb sourceTexture:outA destinationTexture:outB];
    [broad encodeToCommandBuffer:cb sourceTexture:outB destinationTexture:outC];
    enc = [cb computeCommandEncoder];
    [enc setComputePipelineState:q];
    [enc setBytes:param length:size atIndex:0];
    [enc setTexture:outA atIndex:0];
    [enc setTexture:outB atIndex:1];
    [enc setTexture:outC atIndex:2];
    [enc setTexture:art atIndex:3];
    [enc setTexture:outD atIndex:4];
    [enc dispatchThreads:MTLSizeMake(w, h, 1)
        threadsPerThreadgroup:MTLSizeMake(16, 8, 1)];
    [enc endEncoding];
    [cb commit];
    [cb waitUntilCompleted];
    if (cb.error)
      NSLog(@"%@", cb.error);
    [outD getBytes:dest
        bytesPerRow:4 * w
         fromRegion:MTLRegionMake2D(0, 0, w, h)
        mipmapLevel:0];
  }
}
