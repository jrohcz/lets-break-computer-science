"""Drive a temporary QEMU calendar with real keyboard events. No saved user files."""
from guest import Guest
from medium import provision, recover, installed
from check_guest import change, converted, rotate, verify
import sys


def main(commands):
    data=provision()
    todo=iter(commands)
    done=False
    while not done:
        with Guest(data) as p:
            p.ready()
            verify(p,data)
            print('boot',p.row(12),p.row(14),data.hex())
            for op in todo:
                if op=='reboot':
                    assert p.cut()==data
                    break
                if op=='f2':
                    p.key('f2')
                    data=converted(data)
                    p.wait(lambda:'+' in p.row(15))
                    verify(p,data)
                elif op in ('f3','f4','f5'):
                    data=rotate(p,data,int(op[1])-3)
                elif len(op)==9 and op.isascii() and op.isdigit() and op[0] in '123':
                    try:
                        i=int(op[0])-1
                        a,h,b,k=map(int,(op[1:3],op[3:5],op[5:7],op[7:9]))
                        if h>=60 or k>=60:
                            raise ValueError('bad minute')
                        a=a*60+h
                        b=b*60+k
                        installed(data,i,(a,b,*recover(data)[0][i][2:]))
                    except ValueError:
                        p.text(op)
                        p.wait(lambda:p.row(15)==op+' !')
                        verify(p,data)
                        print('rejected',op)
                        continue
                    data=change(p,data,i,a,b)
                else:
                    raise SystemExit('Use iHHMMHHMM for i in 1..3, f2, f3, f4, f5 or reboot')
                print(op,p.row(12),p.row(14),data.hex())
            else:
                done=True


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main(sys.argv[1:] or ['212001245','f4','reboot','f2','211451200','reboot'])
