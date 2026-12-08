// Review-only CLI. Compiled with the original builder/build.go; not part of the released EXE.
package main
import("fmt"; "os")
func main(){
 if len(os.Args)!=5 { fmt.Fprintln(os.Stderr,"usage: rebuild_driver runtime-dir fonts-dir launcher.exe output.exe"); os.Exit(2) }
 files,err:=collect(os.Args[1],os.Args[2]); if err!=nil { panic(err) }
 blob,err:=makeOverlay(files); if err!=nil { panic(err) }
 launcher,err:=os.ReadFile(os.Args[3]); if err!=nil { panic(err) }
 hash,err:=writeOutput(os.Args[4],launcher,blob); if err!=nil { panic(err) }
 fmt.Println("Rebuilt SHA-256:",hash)
}
