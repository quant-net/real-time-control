class RTCUtils:
    def convert_class_name_to_ref_name(self, class_instance):
        class_name = class_instance.__class__.__name__
        str_builder = []
        for idx, c in enumerate(class_name):
            if idx == 0:
                str_builder.append(c.lower())
                continue
            if idx > 0 and c.isupper() and idx+1 < len(class_name):
                str_builder.extend(('_', c.lower()))
            else:
                str_builder.append(c)
        return ''.join(str_builder)

    def merge_params_to_parent(self, env_sequences: list) -> None:
        for sequence in env_sequences:     
            sequence_ref = RTCUtils.convert_class_name_to_ref_name(
                self, sequence)
            print(sequence_ref)
            for params in dir(sequence):
                if params in dir(self):
                    continue
                exec(f'self.{params} = self.{sequence_ref}.{params}')
