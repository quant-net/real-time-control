from artiq.experiment import *
from artiq.coredevice import urukul


class TLDDSTest2(EnvExperiment):
    def build(self):
        self.setattr_device("core")
        self.setattr_device("ttl1")
        self.setattr_device("ttl9")
        self.setattr_device("urukul1_ch3")
        self.urukul_cpld = self.get_device("urukul1_cpld")

    def prepare(self):
        self.freq = 80.14*MHz
        self.amp = 0.2
        self.delay = 5*us
        self.amplitudes = [
            0.057,
            0.165,
            0.241,
            0.192,
            0.152,
            0.130,
            0.105,
            0.079,
            0.060,
            0.043,
            0.0,
        ]
        self.delays = [0.000001, 0.000001, 0.000001, 0.000001, 0.000002, 0.000002,
                       0.000003, 0.000004, 0.000005, 0.000008, 0.000000]

    @kernel
    def init_dds(self):
        # Assert MASTER_RESET signal
        delay(1 * ms)
        self.urukul_cpld.cfg_write(self.urukul_cpld.cfg_reg | (1 << urukul.CFG_RST))
        delay(100 * us)
        self.urukul_cpld.cfg_write(self.urukul_cpld.cfg_reg & ~(1 << urukul.CFG_RST))
        # Initialize
        delay(5 * ms)
        self.urukul_cpld.init()
        self.urukul1_ch3.init()
        self.urukul1_ch3.cfg_sw(True)
        self.urukul1_ch3.set_att(6.*dB)

    @kernel
    def run(self):
        self.core.reset()
        self.ttl1.input()
        #self.ttl9.output()
        self.init_dds()

        # n = 0
        approach = 0
        use_ttl_in = True
        while True:
            self.core.break_realtime()
            # t1 = self.core.mu_to_seconds(now_mu())
            # self.core.wait_until_mu(now_mu())
            #with parallel:
            #    with sequential:
            #        self.ttl9.pulse(5*us)
            #        delay(5*us)
            #    with sequential:
            if use_ttl_in:
                # delay(50*us)
                t_end = self.ttl1.gate_rising(10*us)

                # delay(100*ns) # Needed to reestablish positive slack

                t_edge = self.ttl1.timestamp_mu(t_end)
            else:
                t_edge = 1
            # self.core.wait_until_mu(now_mu())
            
            
            with parallel:
                if t_edge > 0:
                    
                    with sequential:
                        #print(t_edge)
                        #if use_ttl_in:
                        #    delay(40*us)

                        self.core.break_realtime()
                        # self.urukul1_ch3.set(amplitude=0.5, frequency=self.freq)
                        self.urukul1_ch3.sw.on()
                        

                        for i in range(len(self.delays)):                            
                            #self.urukul1_ch3.sw.on()
                        #     #delay(200*ns)
                            delay(self.delays[i]*s)
                            self.urukul1_ch3.set(
                                frequency=self.freq,
                                amplitude=self.amplitudes[i])
                        self.urukul1_ch3.sw.off()
                        # self.urukul1_ch3.sw.off()
                        # #at_mu(t_edge)

                if use_ttl_in:
                    while self.ttl1.timestamp_mu(now_mu()) >= 0:
                        pass



            #while t_edge == -1:
            #print(t_edge)
            #    continue
            # if t_edge > -1:
            #     if approach == 0:
            #         for i in range(len(self.delays)):
            #             self.urukul1_ch3.sw.on()
            #             delay(50*us)
            #             # delay(100*us)
            #             self.urukul1_ch3.set(
            #                 frequency=self.freq,
            #                 amplitude=self.amplitudes[i])
            #             delay(self.delays[i]*us)
            #             self.urukul1_ch3.sw.off()
            #     elif approach == 1:

            #         self.urukul1_ch3.sw.on()
            #         #self.core.wait_until_mu(now_mu())
            #         delay(self.delay)
            #         self.urukul1_ch3.set(
            #             frequency=self.freq,
            #             amplitude=self.amp)
            #         #self.core.wait_until_mu(now_mu())
            #         delay(10*us)
            #         #self.core.wait_until_mu(now_mu())
            #         self.urukul1_ch3.sw.off()
            #         #self.core.wait_until_mu(now_mu())
            #     at_mu(t_edge)
            #else:
            #    self.core.wait_until_mu(now_mu())


                #delay(200*ns)
                #self.urukul1_ch3.set(
                #    frequency=self.freq,
                #    amplitude=self.amplitudes[i])
                #delay(self.delays[i]*us)
                #self.urukul1_ch3.sw.off()
            #n += 1
            #if n > 1000000:
             #   break


                                #opens gate for rising edges to be detected on TTL0
                                #sets variable t_end as time(in MUs) at which detection stops
            #delay(100*ns)       # Needed to reestablish positive slack


            #self.core.wait_until_mu(now_mu())
            #t_edge = self.ttl11.timestamp_mu(t_end)
                                #sets variable t_edge as time(in MUs) at which first edge is detected
                                #if no edge is detected, sets t_edge to -1

            #if t_edge > 0:
                # print('Have signal', n)
                #self.urukul1_ch3.set(
                #    frequency=self.freq,
                #    amplitude=self.amp)
            #     for i in range(10):
            #         self.urukul1_ch3.sw.on()
            #         delay(200*ns)
            #         self.urukul1_ch3.set(
            #             frequency=self.freq,
            #             amplitude=self.amplitudes[i])
            #         delay(self.delays[i]*us)
            #         self.urukul1_ch3.sw.off()
            #     # delay(10*us)
            #     #self.urukul1_ch3.sw.off()
            #     #at_mu(now_mu())
            #     n+=1
            # else:
            #     n+=1
            # self.core.wait_until_mu(now_mu())
            # while self.ttl11.timestamp_mu(now_mu()) >= 0:
            #     pass




            # try:
            #     if t_edge > 0:
            #         self.urukul1_ch3.sw.on()
            #         self.urukul1_ch3.set(
            #             frequency=self.freq,
            #             amplitude=self.amp)
            #         delay(self.delay)
            #         self.urukul1_ch3.sw.off()


            #         at_mu(now_mu())
            # except RTIOUnderflow:
            #     print("RTIOUnderflow", n)
            #     break

            # if t_edge > 0:                          #runs if an edge has been detected

            #     self.urukul1_ch3.sw.on()
            #     self.urukul1_ch3.set(
            #         frequency=self.freq,
            #         amplitude=self.amp)
            #     delay(self.delay)
            #     self.urukul1_ch3.sw.off()


                #self.core.break_realtime()
                #at_mu(t_edge)                       #set time cursor to position of edge
                #delay(5*us)                         #5us delay, to prevent underflow
                #try:
                    # '''
                    # self.urukul1_ch3.sw.on()
                    # delay(200*ns)
                    # self.urukul1_ch3.set(
                    #             frequency=self.freq,
                    #             amplitude=self.amp)
                    # delay(self.delay)
                    # self.urukul1_ch3.set(amplitude=0.0)
                    # self.urukul1_ch3.sw.off()
                    # '''
                    # self.core.break_realtime()
                #     for i in range(10):
                #         self.urukul1_ch3.sw.on()
                #         delay(200*ns)
                #         self.urukul1_ch3.set(
                #                 frequency=self.freq,
                #                 amplitude=self.amplitudes[i])
                #         delay(self.delays[i]*us)
                #         self.urukul1_ch3.sw.off()
                #     self.urukul1_ch3.sw.on()
                #     delay(200*ns)
                #     self.urukul1_ch3.set(amplitude=0.0)
                #     self.urukul1_ch3.sw.off()

                # except RTIOUnderflow:
                #     print("RTIOUnderflow")
                #     pass

            # Clear out TTL ins
            #with parallel:
            #    while self.ttl11.timestamp_mu(now_mu()) >= 0:
            #        pass
            #self.core.wait_until_mu(now_mu())
            #t2 = self.core.mu_to_seconds(now_mu())
            #print(t2 - t1)


            #if n > 10000:
            #    break                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               ~                                                 