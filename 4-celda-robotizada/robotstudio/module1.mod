MODULE Module1

    ! ---------------- Targets ----------------
    CONST robtarget Target10_PICK_3:=[[261.040990681,-535,955.000079356],[0,0,1,0],[-1,0,0,0],[9E+09,9E+09,9E+09,9E+09,9E+09,9E+09]];
    CONST robtarget Target10_PICK_2:=[[261.041,-535,455],[0,0,1,0],[0,0,0,0],[9E+09,9E+09,9E+09,9E+09,9E+09,9E+09]];
    CONST robtarget Target10_PICK:=[[261.041,-535,155],[0,0,1,0],[0,0,0,0],[9E+09,9E+09,9E+09,9E+09,9E+09,9E+09]];
    CONST robtarget Target10_PLACE_4:=[[-970,-380,1094],[0,0,1,0],[0,0,0,0],[9E+09,9E+09,9E+09,9E+09,9E+09,9E+09]];
    CONST robtarget Target10_PLACE_3:=[[-970,-380,594],[0,0,1,0],[0,0,0,0],[9E+09,9E+09,9E+09,9E+09,9E+09,9E+09]];
    CONST robtarget Target10_PLACE:=[[-970,-380,344],[0,0,1,0],[0,0,0,0],[9E+09,9E+09,9E+09,9E+09,9E+09,9E+09]];
    CONST robtarget HOME:=[[1505,0,1306],[0,0,1,0],[0,0,0,0],[9E+09,9E+09,9E+09,9E+09,9E+09,9E+09]];

    ! ---------------- Variables internas ----------------
    VAR num off_caja:=0;
    VAR intnum intStop;

    ! ---------------- Variables para IoT Gateway / Node-RED ----------------
    PERS bool bStart:=FALSE;        ! TRUE = marcha, FALSE = paro (escribe Node-RED)
    PERS bool bStop:=FALSE;         ! Ya no se usa en la lógica (se deja por compatibilidad)
    PERS num nEstado:=1;            ! 0=Reposo 1=Operando 2=Parado
    PERS num nCiclos:=3;            ! Cajas paletizadas
    PERS bool bSensorCaja:=FALSE;   ! Node-RED la pone en TRUE cuando NX activa el sensor

    ! ---------------- Programa principal ----------------
    PROC main()
        MoveJ HOME,v1000,z100,TCP_VacuumGripper\WObj:=wobj0;
        nEstado:=0;

        ! Interrupción: se dispara cada vez que bStart cambia de valor
        IDelete intStop;
        CONNECT intStop WITH trapStop;
        IPers bStart, intStop;

        WHILE TRUE DO
            ! Suministro: una caja por cada activación del sensor de NX
            IF bSensorCaja=TRUE THEN
                create_box;
                bSensorCaja:=FALSE;
            ENDIF

            IF bStart=TRUE THEN
                nEstado:=1;
                IF DI_sensor=1 THEN
                    PathCaja;
                ELSE
                    WaitTime 0.2;
                ENDIF
            ELSE
                nEstado:=2;
                WaitTime 0.2;
            ENDIF
        ENDWHILE
    ENDPROC

    ! ---------------- Parada inmediata y reanudación ----------------
    TRAP trapStop
        IF bStart=FALSE THEN
            StopMove;                   ! Frena el robot en el punto actual
            nEstado:=2;
            WaitUntil bStart=TRUE;      ! Espera el START
            StartMove;                  ! Continúa la trayectoria donde quedó
            nEstado:=1;
        ENDIF
    ENDTRAP

    PROC create_box()
        Set DO_caja;
        WaitTime 2;
        Reset DO_caja;
    ENDPROC

    PROC PathCaja()
        Path_PICK;
        Path_PLACE;
        nCiclos:=nCiclos+1;
        ! Estiba completa (3 cajas de 150 mm): reiniciar
        IF off_caja>=450 THEN
            off_caja:=0;
            ISleep intStop;             ! Evita que este cambio dispare el TRAP
            bStart:=FALSE;
            nEstado:=0;
            IWatch intStop;
        ENDIF
    ENDPROC

    PROC Path_PICK()
        MoveJ Target10_PICK_3,v1000,z100,TCP_VacuumGripper\WObj:=WO_Pick;
        MoveL Target10_PICK_2,v1000,z100,TCP_VacuumGripper\WObj:=WO_Pick;
        MoveLDO Target10_PICK,v500,fine,TCP_VacuumGripper\WObj:=WO_Pick,DO_ventosa,1;
        WaitTime 1;
        MoveL Target10_PICK_2,v1000,z100,TCP_VacuumGripper\WObj:=WO_Pick;
        MoveL Target10_PICK_3,v1000,z100,TCP_VacuumGripper\WObj:=WO_Pick;
    ENDPROC

    PROC Path_PLACE()
        MoveJ Target10_PLACE_4,v1000,z100,TCP_VacuumGripper\WObj:=WO_Place;
        MoveL offs(Target10_PLACE_3,0,0,off_caja),v1000,z100,TCP_VacuumGripper\WObj:=WO_Place;
        MoveLDO offs(Target10_PLACE,0,0,off_caja),v500,fine,TCP_VacuumGripper\WObj:=WO_Place,DO_ventosa,0;
        WaitTime 1;
        MoveL offs(Target10_PLACE_3,0,0,off_caja),v1000,z100,TCP_VacuumGripper\WObj:=WO_Place;
        off_caja:=off_caja+150;
        MoveL Target10_PLACE_4,v1000,z100,TCP_VacuumGripper\WObj:=WO_Place;
        MoveJ HOME,v1000,z100,TCP_VacuumGripper\WObj:=wobj0;
    ENDPROC

ENDMODULE