# 반도체 설비 센서 데이터 분석

2026년 11월 반도체 AI 응용 실습에서 다룬 센서 결측치 점검을 바탕으로, 포트폴리오 정리 과정에서 분석 코드를 작성하고 그래프와 요약표를 다시 생성했습니다.

## 결과

- `sensor.csv`는 220,320행입니다. `sensor_15`는 전부 결측, `sensor_50`은 77,017건(35.0%), `sensor_51`은 15,383건(7.0%)이 결측이었습니다. 결측률 50% 이상은 검토 대상으로 표시했습니다.
- 결측이 적은 센서 네 개를 골라 시간순 인접 관측의 변화량을 재표집했습니다. 30단계 경로 2,000개를 사용했습니다. 시간 간격과 장기 의존성을 별도로 모델링하지 않았으므로, 그래프는 변화량 재표집 예시로 해석합니다.
- `trackB_process_sensor.csv`의 13,050행에서 상태는 RUN 12,983건, PM 60건, ALARM 7건이었습니다. 기록된 불량 건수는 전부 0이므로 고장이나 불량 예측 모델의 성능을 평가할 수 없습니다.

![센서 변화량 재표집 결과](sensor_bootstrap.png)

원본 CSV는 재배포 권한을 확인할 수 없어 포함하지 않았습니다. 저장소에서 요약표와 그래프를 볼 수 있습니다. 다시 실행하면 기본 출력 폴더 `results/`에 새 결과가 생성됩니다.

## 재실행

```bash
python -m pip install -r requirements.txt
python analyze.py --sensor-input data/sensor.csv --process-input data/trackB_process_sensor.csv
```

`python analyze.py --output demo`를 실행하면 원본 데이터 없이도 고정 난수 시드를 사용한 합성 시뮬레이션을 재현할 수 있습니다.
